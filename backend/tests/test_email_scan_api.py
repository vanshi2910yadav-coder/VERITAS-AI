
"""Integration tests for the Stage 5 email phishing scanning API."""

from __future__ import annotations

import json
import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from contextlib import closing
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class TestEmailScanApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmpdir = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls._tmpdir.name) / "test_email.db"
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
                with urllib.request.urlopen(
                    f"{cls.base_url}/api/health",
                    timeout=1.5,
                ) as resp:
                    if resp.status == 200:
                        return
            except Exception:
                time.sleep(0.2)

        cls._proc.terminate()
        output, _ = cls._proc.communicate(timeout=5)
        cls._tmpdir.cleanup()

        raise RuntimeError(
            f"Timed out waiting for test FastAPI server.\n{output}"
        )

    @classmethod
    def tearDownClass(cls) -> None:
        cls._proc.terminate()

        try:
            cls._proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            cls._proc.kill()
            cls._proc.wait(timeout=5)

        cls._tmpdir.cleanup()

    def _upload_email(
        self,
        filename: str,
        content: bytes,
    ) -> tuple[int, dict]:
        boundary = "----VeritasEmailTestBoundary"

        payload = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
            "Content-Type: message/rfc822\r\n\r\n"
        ).encode("utf-8") + content + (
            f"\r\n--{boundary}--\r\n"
        ).encode("utf-8")

        req = urllib.request.Request(
            f"{self.base_url}/api/scan/email",
            data=payload,
            headers={
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "Accept": "application/json",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=10.0) as resp:
                return resp.status, json.loads(
                    resp.read().decode("utf-8")
                )
        except urllib.error.HTTPError as err:
            return err.code, json.loads(
                err.read().decode("utf-8")
            )

    def test_valid_email_upload(self) -> None:
        email = (
            b"From: security@example.com\r\n"
            b"To: user@example.org\r\n"
            b"Subject: Normal project update\r\n"
            b"Content-Type: text/plain; charset=utf-8\r\n"
            b"\r\n"
            b"Hello, here is the project update.\r\n"
        )

        status_code, body = self._upload_email("normal.eml", email)

        self.assertEqual(status_code, 200)
        self.assertEqual(body["filename"], "normal.eml")
        self.assertEqual(body["sender"], "security@example.com")
        self.assertEqual(body["subject"], "Normal project update")
        self.assertIn(body["risk_level"], ("low", "medium", "high"))
        self.assertGreaterEqual(body["risk_score"], 0)
        self.assertLessEqual(body["risk_score"], 100)
        self.assertEqual(body["analysis_method"], "static_heuristics")
        self.assertIn("scan_id", body)
        self.assertIn("safety_disclaimer", body)

    def test_email_scan_is_persisted_in_database(self) -> None:
        email = (
            b"From: security@example.com\r\n"
            b"To: user@example.org\r\n"
            b"Subject: Database persistence test\r\n"
            b"Content-Type: text/plain; charset=utf-8\r\n"
            b"\r\n"
            b"This email verifies SQLite persistence.\r\n"
        )

        status_code, body = self._upload_email(
            "persistence.eml",
            email,
        )

        self.assertEqual(status_code, 200)

        with closing(sqlite3.connect(self.db_path)) as connection:
            row = connection.execute(
                """
                SELECT scan_id, filename, sender, subject,
                       risk_score, risk_level, analysis_json, created_at
                FROM email_scan_results
                WHERE scan_id = ?
                """,
                (body["scan_id"],),
            ).fetchone()

        self.assertIsNotNone(row)
        assert row is not None

        self.assertEqual(row[0], body["scan_id"])
        self.assertEqual(row[1], "persistence.eml")
        self.assertEqual(row[2], "security@example.com")
        self.assertEqual(row[3], "Database persistence test")
        self.assertEqual(row[4], body["risk_score"])
        self.assertEqual(row[5], body["risk_level"])

        stored_analysis = json.loads(row[6])

        self.assertEqual(stored_analysis["scan_id"], body["scan_id"])
        self.assertEqual(stored_analysis["subject"], body["subject"])
        self.assertEqual(stored_analysis["filename"], body["filename"])
        self.assertTrue(row[7])

    def test_email_with_suspicious_url(self) -> None:
        email = (
            b"From: alerts@example.com\r\n"
            b"To: user@example.org\r\n"
            b"Subject: Urgent account verification\r\n"
            b"Content-Type: text/plain; charset=utf-8\r\n"
            b"\r\n"
            b"Verify your account immediately: "
            b"http://192.168.1.10/login\r\n"
        )

        status_code, body = self._upload_email(
            "suspicious.eml",
            email,
        )

        self.assertEqual(status_code, 200)
        self.assertTrue(body["extracted_urls"])

        self.assertTrue(
            any(
                item["url"] == "http://192.168.1.10/login"
                for item in body["url_predictions"]
            )
        )

        self.assertGreater(body["risk_score"], 0)

    def test_rejects_non_eml_file(self) -> None:
        status_code, body = self._upload_email(
            "message.txt",
            b"Hello",
        )

        self.assertEqual(status_code, 415)
        self.assertIn("detail", body)

    def test_rejects_empty_email_file(self) -> None:
        status_code, body = self._upload_email(
            "empty.eml",
            b"",
        )

        self.assertEqual(status_code, 422)
        self.assertIn("detail", body)

    def test_rejects_oversized_email_file(self) -> None:
        status_code, body = self._upload_email(
            "large.eml",
            b"A" * (25 * 1024 * 1024 + 1),
        )

        self.assertEqual(status_code, 413)
        self.assertIn("detail", body)


if __name__ == "__main__":
    unittest.main()
