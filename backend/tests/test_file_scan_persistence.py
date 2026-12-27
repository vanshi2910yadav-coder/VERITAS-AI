
"""Integration tests for file scan SQLite persistence."""

from __future__ import annotations

import hashlib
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


class TestFileScanPersistence(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmpdir = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls._tmpdir.name) / "test_file.db"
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
                ) as response:
                    if response.status == 200:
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
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(cls._proc.pid)], capture_output=True) if os.name == "nt" else cls._proc.terminate()

        try:
            cls._proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            cls._proc.kill()
            cls._proc.wait(timeout=5)

        cls._tmpdir.cleanup()

    def _upload_file(
        self,
        filename: str,
        content: bytes,
    ) -> tuple[int, dict]:
        boundary = "----VeritasFileTestBoundary"

        payload = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
            "Content-Type: application/pdf\r\n\r\n"
        ).encode("utf-8") + content + (
            f"\r\n--{boundary}--\r\n"
        ).encode("utf-8")

        request = urllib.request.Request(
            f"{self.base_url}/api/intake/file",
            data=payload,
            headers={
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "Accept": "application/json",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(
                request,
                timeout=10.0,
            ) as response:
                return response.status, json.loads(
                    response.read().decode("utf-8")
                )
        except urllib.error.HTTPError as error:
            return error.code, json.loads(
                error.read().decode("utf-8")
            )

    def test_file_scan_is_persisted_in_database(self) -> None:
        pdf_content = b"%PDF-1.7\nVERITAS persistence test\n"
        expected_sha256 = hashlib.sha256(pdf_content).hexdigest()

        status_code, body = self._upload_file(
            "persistence.pdf",
            pdf_content,
        )

        self.assertEqual(status_code, 201)
        self.assertIn("id", body)
        self.assertEqual(body["metadata"]["filename"], "persistence.pdf")
        self.assertEqual(body["metadata"]["sha256"], expected_sha256)

        with closing(sqlite3.connect(self.db_path)) as connection:
            row = connection.execute(
                """
                SELECT scan_id, intake_id, filename, sha256,
                       byte_size, detected_type, signature_valid,
                       risk_score, risk_level, analysis_json, created_at
                FROM file_scan_results
                WHERE scan_id = ?
                """,
                (body["id"],),
            ).fetchone()

        self.assertIsNotNone(row)
        assert row is not None

        self.assertEqual(row[0], body["id"])
        self.assertEqual(row[1], body["id"])
        self.assertEqual(row[2], "persistence.pdf")
        self.assertEqual(row[3], expected_sha256)
        self.assertEqual(row[4], len(pdf_content))
        self.assertEqual(row[5], "pdf")
        self.assertTrue(bool(row[6]))
        self.assertEqual(row[7], body["threat_analysis"]["risk_score"])
        self.assertEqual(row[8], body["threat_analysis"]["risk_level"])
        self.assertTrue(row[10])

        stored_analysis = json.loads(row[9])

        self.assertEqual(
            stored_analysis["metadata"]["sha256"],
            expected_sha256,
        )
        self.assertEqual(
            stored_analysis["signature_analysis"]["detected_type"],
            "pdf",
        )
        self.assertEqual(
            stored_analysis["threat_analysis"]["risk_score"],
            body["threat_analysis"]["risk_score"],
        )


if __name__ == "__main__":
    unittest.main()
