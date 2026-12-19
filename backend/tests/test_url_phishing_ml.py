"""Automated tests for VERITAS AI Stage 2 phishing URL detection and Stage 1 preservation."""

from __future__ import annotations

import json
import math
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ml.url_detector import (  # noqa: E402
    DEFAULT_META_PATH,
    DEFAULT_MODEL_PATH,
    predict_url_risk,
)
from app.ml.url_features import (  # noqa: E402
    FEATURE_NAMES,
    extract_explainable_signals,
    extract_numeric_vector,
)


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class TestUrlFeatures(unittest.TestCase):
    def test_numeric_vector_shape_and_values(self) -> None:
        vec = extract_numeric_vector("https://github.com/openai/whisper")
        self.assertEqual(len(vec), len(FEATURE_NAMES))
        self.assertTrue(all(isinstance(v, float) and math.isfinite(v) for v in vec))

    def test_explainable_signals_detect_suspicious_patterns(self) -> None:
        signals = extract_explainable_signals(
            "http://192.168.1.10/paypal/login.php?verify=1"
        )
        codes = {sig.code for sig in signals}
        self.assertIn("ip_literal_host", codes)
        self.assertIn("brand_mismatch", codes)
        self.assertIn("credential_lure_tokens", codes)
        self.assertIn("non_https_scheme", codes)


class TestTrainedUrlModel(unittest.TestCase):
    def test_model_artifacts_and_metadata_exist(self) -> None:
        self.assertTrue(DEFAULT_MODEL_PATH.exists(), "Trained .joblib model missing")
        self.assertTrue(DEFAULT_META_PATH.exists(), "Model metadata JSON missing")
        meta = json.loads(DEFAULT_META_PATH.read_text(encoding="utf-8"))
        test_metrics = meta["test_metrics"]
        for metric in ("accuracy", "precision", "recall", "f1_score", "roc_auc"):
            self.assertIn(metric, test_metrics)
            self.assertGreater(test_metrics[metric], 0.85)

    def test_prediction_outputs_and_safety_caveat(self) -> None:
        legit = predict_url_risk("https://github.com/openai/whisper")
        phish = predict_url_risk("http://192.168.1.10/paypal/login.php?verify=1")

        self.assertAlmostEqual(
            legit.phishing_probability + legit.legitimate_probability,
            1.0,
            places=3,
        )
        self.assertGreaterEqual(legit.model_confidence, 0.5)
        self.assertNotIn("safe", legit.verdict)
        self.assertIn("never guarantees", legit.safety_disclaimer.lower())

        self.assertEqual(phish.predicted_label, "phishing")
        self.assertEqual(phish.verdict, "high_phishing_risk")
        self.assertGreater(phish.phishing_probability, legit.phishing_probability)


class TestVeritasApiEndpoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmpdir = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls._tmpdir.name) / "test_veritas.db"
        cls.port = _find_free_port()
        cls.base_url = f"http://127.0.0.1:{cls.port}"

        env = os.environ.copy()
        env["VERITAS_DB_PATH"] = str(cls.db_path)

        cls._proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(cls.port),
            ],
            cwd=str(BACKEND_DIR),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )

        deadline = time.monotonic() + 15.0
        while time.monotonic() < deadline:
            try:
                with urllib.request.urlopen(f"{cls.base_url}/api/health", timeout=1.5) as resp:
                    if resp.status == 200:
                        return
            except Exception:  # noqa: BLE001
                time.sleep(0.2)
        raise RuntimeError("Timed out waiting for test FastAPI server.")

    @classmethod
    def tearDownClass(cls) -> None:
        cls._proc.terminate()
        try:
            cls._proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            cls._proc.kill()
        cls._tmpdir.cleanup()

    def _request_json(self, method: str, path: str, payload: dict | None = None) -> tuple[int, dict | list]:
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"Accept": "application/json"}
        if payload is not None:
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(f"{self.base_url}{path}", data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read().decode("utf-8"))

    def test_health_reports_ml_ready(self) -> None:
        status_code, body = self._request_json("GET", "/api/health")
        self.assertEqual(status_code, 200)
        assert isinstance(body, dict)
        self.assertEqual(body["status"], "ok")
        self.assertTrue(body["modules"]["ml"])
        self.assertTrue(body["ml"]["pipeline_ready"])
        self.assertIsNotNone(body["ml"]["url_model"]["test_accuracy"])

    def test_stage1_url_intake_preserved(self) -> None:
        status_code, body = self._request_json(
            "POST",
            "/api/intake/url",
            {"url": "https://example.com/stage1-check"},
        )
        self.assertEqual(status_code, 201)
        assert isinstance(body, dict)
        self.assertFalse(body["ml_analysis_available"])
        self.assertEqual(body["parsed"]["hostname"], "example.com")

    def test_stage2_scan_url_and_recent_history(self) -> None:
        status_code, body = self._request_json(
            "POST",
            "/api/scan/url",
            {"url": "https://secure-paypal-login-verify.com/account/update"},
        )
        self.assertEqual(status_code, 201)
        assert isinstance(body, dict)
        self.assertEqual(body["predicted_label"], "phishing")
        self.assertEqual(body["verdict"], "high_phishing_risk")
        self.assertIn("accuracy", body["model_test_metrics"])
        self.assertIn("never guarantees", body["safety_disclaimer"].lower())

        recent_code, recent_list = self._request_json("GET", "/api/scans/recent?limit=5")
        self.assertEqual(recent_code, 200)
        assert isinstance(recent_list, list)
        self.assertTrue(any(item["scan_id"] == body["scan_id"] for item in recent_list))

    def test_scan_url_rejects_invalid_scheme(self) -> None:
        status_code, body = self._request_json(
            "POST",
            "/api/scan/url",
            {"url": "javascript:alert(1)"},
        )
        self.assertEqual(status_code, 422)
        assert isinstance(body, dict)
        self.assertEqual(body["code"], "validation_error")

    def test_stage1_file_intake_preserved(self) -> None:
        boundary = "----VeritasTestBoundary"
        payload = (
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="file"; filename="note.txt"\r\n'
            "Content-Type: text/plain\r\n\r\n"
            "hello veritas stage 1\r\n"
            f"--{boundary}--\r\n"
        ).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/api/intake/file",
            data=payload,
            headers={
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "Accept": "application/json",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5.0) as resp:
            self.assertEqual(resp.status, 201)
            body = json.loads(resp.read().decode("utf-8"))
            self.assertFalse(body["ml_analysis_available"])
            self.assertEqual(body["metadata"]["byte_size"], 21)

            self.assertIn("signature_analysis", body)
            self.assertEqual(
                body["signature_analysis"]["detected_type"], "unknown"
            )
            self.assertFalse(
                body["signature_analysis"]["signature_valid"]
            )
            self.assertIsNone(
                body["signature_analysis"]["extension_matches"]
            )
            self.assertEqual(
                body["signature_analysis"]["analysis_status"], "unverified"
            )

if __name__ == "__main__":
    unittest.main()
