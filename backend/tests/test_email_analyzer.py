
"""Unit tests for VERITAS AI Stage 5 email phishing analysis."""

from __future__ import annotations

import unittest

from app.ml.email_analyzer import analyze_email


class TestEmailAnalyzer(unittest.TestCase):

    def test_normal_email_has_low_risk(self) -> None:
        email = b"""\
From: support@example.com
To: user@example.com
Subject: Meeting confirmation
MIME-Version: 1.0
Content-Type: text/plain; charset=utf-8

Hello, your meeting is confirmed for tomorrow.
"""

        result = analyze_email(email)

        self.assertEqual(result.sender, "support@example.com")
        self.assertEqual(result.subject, "Meeting confirmation")
        self.assertEqual(result.risk_level, "low")
        self.assertEqual(result.risk_score, 0)
        self.assertEqual(len(result.indicators), 0)

    def test_sender_reply_to_mismatch(self) -> None:
        email = b"""\
From: support@example.com
Reply-To: attacker@malicious.example
Subject: Account information
Content-Type: text/plain; charset=utf-8

Please contact us if you need assistance.
"""

        result = analyze_email(email)

        codes = {item.code for item in result.indicators}

        self.assertIn("sender_reply_to_mismatch", codes)
        self.assertGreaterEqual(result.risk_score, 30)

    def test_suspicious_language_is_detected(self) -> None:
        email = b"""\
From: security@example.com
Subject: Urgent account suspended
Content-Type: text/plain; charset=utf-8

Verify your account immediately. Click here.
"""

        result = analyze_email(email)

        codes = {item.code for item in result.indicators}

        self.assertIn("suspicious_language", codes)
        self.assertGreater(result.risk_score, 0)

    def test_shortened_url_is_detected(self) -> None:
        email = b"""\
From: sender@example.com
Subject: Important update
Content-Type: text/plain; charset=utf-8

Please visit https://bit.ly/example123 for details.
"""

        result = analyze_email(email)

        codes = {item.code for item in result.indicators}

        self.assertIn("shortened_url", codes)
        self.assertIn("https://bit.ly/example123", result.extracted_urls)

    def test_http_url_is_detected(self) -> None:
        email = b"""\
From: sender@example.com
Subject: Website information
Content-Type: text/plain; charset=utf-8

Visit http://example.com for more information.
"""

        result = analyze_email(email)

        codes = {item.code for item in result.indicators}

        self.assertIn("non_https_url", codes)

    def test_missing_sender_is_detected(self) -> None:
        email = b"""\
Subject: Unknown sender
Content-Type: text/plain; charset=utf-8

Hello.
"""

        result = analyze_email(email)

        codes = {item.code for item in result.indicators}

        self.assertIn("missing_sender", codes)

    def test_empty_email_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            analyze_email(b"")

    def test_risk_score_never_exceeds_100(self) -> None:
        email = b"""\
From: support@example.com
Reply-To: attacker@malicious.example
Subject: Urgent account suspended verify your account immediately
Authentication-Results: spf=fail; dkim=fail; dmarc=fail
Content-Type: text/plain; charset=utf-8

Verify your account immediately.
Visit http://192.168.1.10/login
Visit https://bit.ly/example
"""

        result = analyze_email(email)

        self.assertGreaterEqual(result.risk_score, 0)
        self.assertLessEqual(result.risk_score, 100)


if __name__ == "__main__":
    unittest.main()
