import tempfile
import unittest
from pathlib import Path
from scripts.validate import ROOT, validate, sensitive

class ValidationTests(unittest.TestCase):
    def test_repository(self):
        self.assertEqual(validate(ROOT), [])

    def test_token_pattern(self):
        self.assertTrue(sensitive("gh" + "p_" + "x" * 36))

    def test_private_key_pattern(self):
        self.assertTrue(sensitive("-----BEGIN " + "PRIVATE KEY-----"))

    def test_ordinary_text(self):
        self.assertFalse(sensitive("No credentials required."))

    def test_unexpected_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "unexpected.txt").write_text("sample")
            self.assertIn("Unexpected file: unexpected.txt", validate(root))

    def test_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            try:
                (root / "link").symlink_to(root / "missing")
            except (OSError, NotImplementedError):
                self.skipTest("Symbolic links unavailable")
            self.assertIn("Symlink: link", validate(root))

if __name__ == "__main__":
    unittest.main()
