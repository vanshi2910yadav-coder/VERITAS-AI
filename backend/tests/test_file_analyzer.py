
import unittest

from app.ml.file_analyzer import analyze_file_signature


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


if __name__ == "__main__":
    unittest.main()
