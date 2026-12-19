
import unittest

from app.ml.file_analyzer import (
    analyze_file_signature,
    analyze_file_threat,
)


class TestFileSignatureAnalyzer(unittest.TestCase):
    def test_valid_png_signature(self):
        header = bytes.fromhex("89504e470d0a1a0a")
        result = analyze_file_signature("photo.png", header)

        self.assertEqual(result.detected_type, "png")
        self.assertTrue(result.signature_valid)
        self.assertTrue(result.extension_matches)
        self.assertEqual(result.analysis_status, "verified")

    def test_valid_pdf_signature(self):
        header = b"%PDF-1.7"
        result = analyze_file_signature("document.pdf", header)

        self.assertEqual(result.detected_type, "pdf")
        self.assertTrue(result.signature_valid)
        self.assertTrue(result.extension_matches)
        self.assertEqual(result.analysis_status, "verified")

    def test_extension_mismatch(self):
        header = b"%PDF-1.7"
        result = analyze_file_signature("fake.jpg", header)

        self.assertEqual(result.detected_type, "pdf")
        self.assertTrue(result.signature_valid)
        self.assertFalse(result.extension_matches)
        self.assertEqual(result.analysis_status, "mismatch")

    def test_unknown_signature(self):
        header = b"hello world"
        result = analyze_file_signature("unknown.txt", header)

        self.assertEqual(result.detected_type, "unknown")
        self.assertFalse(result.signature_valid)
        self.assertIsNone(result.extension_matches)
        self.assertEqual(result.analysis_status, "unverified")


class TestFileThreatAnalyzer(unittest.TestCase):
    def test_normal_file_has_low_risk(self):
        signature = analyze_file_signature(
            "photo.png",
            bytes.fromhex("89504e470d0a1a0a"),
        )

        result = analyze_file_threat(
            "photo.png",
            1024,
            signature,
        )

        self.assertEqual(result.risk_score, 0)
        self.assertEqual(result.risk_level, "low")
        self.assertEqual(len(result.indicators), 0)
        self.assertEqual(result.analysis_method, "static_heuristics")

    def test_signature_mismatch_adds_risk(self):
        signature = analyze_file_signature(
            "fake.jpg",
            b"%PDF-1.7",
        )

        result = analyze_file_threat(
            "fake.jpg",
            1024,
            signature,
        )

        self.assertGreater(result.risk_score, 0)
        self.assertIn(
            "signature_mismatch",
            [indicator.code for indicator in result.indicators],
        )

    def test_suspicious_filename_adds_indicator(self):
        signature = analyze_file_signature(
            "payment_document.pdf",
            b"%PDF-1.7",
        )

        result = analyze_file_threat(
            "payment_document.pdf",
            1024,
            signature,
        )

        self.assertIn(
            "suspicious_filename",
            [indicator.code for indicator in result.indicators],
        )

    def test_large_file_adds_indicator(self):
        signature = analyze_file_signature(
            "document.pdf",
            b"%PDF-1.7",
        )

        result = analyze_file_threat(
            "document.pdf",
            21 * 1024 * 1024,
            signature,
        )

        self.assertIn(
            "large_file",
            [indicator.code for indicator in result.indicators],
        )

    def test_double_extension_adds_high_risk_indicator(self):
        signature = analyze_file_signature(
            "invoice.pdf.exe",
            b"unknown content",
        )

        result = analyze_file_threat(
            "invoice.pdf.exe",
            1024,
            signature,
        )

        self.assertIn(
            "double_extension",
            [indicator.code for indicator in result.indicators],
        )


if __name__ == "__main__":
    unittest.main()
