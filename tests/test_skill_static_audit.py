import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts.skill_static_audit import audit

class StaticAuditTest(unittest.TestCase):
    def test_individual_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            (root / "SKILL.md").write_text("test", encoding="utf-8")
            subprocess.run(["git", "-C", str(root), "add", "SKILL.md"], check=True)
            output = Path(tmp) / "reports"
            real_run = subprocess.run
            def fake_run(code):
                def run(command, *args, **kwargs):
                    if command[0] == "skillevaluator":
                        return subprocess.CompletedProcess(command, code)
                    return real_run(command, *args, **kwargs)
                return run
            with patch("scripts.skill_static_audit.subprocess.run", side_effect=fake_run(0)):
                records = audit(root, output)
            self.assertTrue(records["SKILL.md"]["static_pass"])
            self.assertFalse(records["SKILL.md"]["runtime_pass"])
            self.assertFalse(records["SKILL.md"]["security_pass"])
            self.assertTrue((output / "results.json").is_file())
            with patch("scripts.skill_static_audit.subprocess.run", side_effect=fake_run(1)):
                self.assertFalse(audit(root, output)["SKILL.md"]["static_pass"])
            with self.assertRaises(ValueError):
                audit(root, root / "reports")
