import json
from pathlib import Path
import tempfile
import unittest
from scripts.audit import audit

class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_duplicates_and_no_content_disclosure(self):
        for name in ("first.py", "second.py"):
            (self.root / name).write_text("private sample content")
        report = audit(self.root)
        self.assertEqual(report["exact_duplicates"], {"groups": 1, "extra_copies": 1})
        self.assertNotIn("private sample content", json.dumps(report))
        self.assertNotIn("first.py", json.dumps(report))
        self.assertEqual((self.root / "first.py").read_text(), "private sample content")

    def test_sensitive_and_generated(self):
        (self.root / "secret.py").write_text("sample")
        (self.root / "node_modules").mkdir()
        (self.root / "node_modules" / "a.js").write_text("sample")
        (self.root / ".env").write_text("sample")
        self.assertEqual(audit(self.root)["counts"]["hashed_files"], 0)

    def test_links(self):
        (self.root / "target.py").write_text("sample")
        try:
            (self.root / "link.py").symlink_to(self.root / "target.py")
        except (OSError, NotImplementedError):
            self.skipTest("Symbolic links unavailable")
        report = audit(self.root)
        self.assertEqual(report["counts"]["skipped_links"], 1)
        self.assertEqual(report["counts"]["hashed_files"], 1)

    def test_limit(self):
        for i in range(3):
            (self.root / f"{i}.py").write_text("sample")
        report = audit(self.root, 1)
        self.assertTrue(report["truncated"])
        self.assertEqual(report["counts"]["entries"], 1)

    def test_markers_and_manifest(self):
        for name in ("README.md", "LICENSE", "package.json"):
            (self.root / name).write_text("sample")
        report = audit(self.root)
        self.assertEqual(report["documentation_and_structure_score"], 2)
        self.assertIn("manifest_without_detected_lockfile", report["risk_signals"])
        self.assertEqual(report["dependency_vulnerabilities"], "not_checked")

    def test_large(self):
        (self.root / "large.py").write_bytes(b"x" * (1024 * 1024 + 1))
        self.assertEqual(audit(self.root)["counts"]["skipped_large"], 1)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            audit(self.root / "absent")
        with self.assertRaises(ValueError):
            audit(self.root, 0)
