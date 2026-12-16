import subprocess
import tempfile
import unittest
from pathlib import Path
from scripts.git_security_gate import scan, sensitive_path

class GitSecurityGateTest(unittest.TestCase):
    def test_names(self):
        self.assertTrue(sensitive_path("config/.env.production"))
        self.assertTrue(sensitive_path("keys/server.pem"))
        self.assertFalse(sensitive_path(".env.example"))

    def test_staged_content(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            def git(*args):
                subprocess.run(["git", "-C", directory, *args], check=True, capture_output=True)
            git("init")
            (root / "config.txt").write_text("token=" + "gh" + "p_" + "A" * 36, encoding="utf-8")
            git("add", "config.txt")
            result = scan(root, staged=True)
            self.assertEqual(result["decision"], "REVIEW")
            self.assertEqual(result["findings"], [{"rule": "credential_signature", "path": "config.txt"}])
            (root / "config.txt").write_text("token=placeholder", encoding="utf-8")
            git("add", "config.txt")
            self.assertEqual(scan(root, staged=True)["decision"], "NO_SIGNAL")

if __name__ == "__main__":
    unittest.main()
