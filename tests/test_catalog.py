import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.catalog import build, search, overlap
from scripts.validate import MODULES, ROOT

class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = build()

    def test_all_modules_and_master(self):
        self.assertEqual({e["id"] for e in self.entries}, {"master", *MODULES})
        self.assertEqual(len(self.entries), len(MODULES) + 1)

    def test_metadata(self):
        for entry in self.entries:
            self.assertEqual(entry["license"], "MIT")
            self.assertEqual(entry["toolkit_version"], (ROOT / "VERSION").read_text().strip())
            self.assertEqual(entry["origin"], "built_in")
            self.assertEqual(entry["provenance_path"], "REFERENCES.md")
            self.assertRegex(entry["sha256"], r"^[a-f0-9]{64}$")
            self.assertTrue((ROOT / entry["path"]).is_file())

    def test_deterministic(self):
        self.assertEqual(self.entries, build())

    def test_bilingual_search(self):
        self.assertIn("games", [x["id"] for x in search(self.entries, "jogo")])
        self.assertIn("security", [x["id"] for x in search(self.entries, "segurança")])
        self.assertIn("creative-motion", [x["id"] for x in search(self.entries, "animação")])

    def test_unknown_search(self):
        self.assertEqual(search(self.entries, "qzxnonexistent"), [])

    def test_invalid_search(self):
        for query in ("", " ", "!" * 5, "x" * 201):
            with self.assertRaises(ValueError):
                search(self.entries, query)

    def test_shared_routing_is_not_equivalence(self):
        r = overlap(self.entries)
        self.assertFalse(r["semantic_equivalence_verified"])
        self.assertFalse(r["automatic_removal"])
        self.assertTrue(any(set(x["modules"]) == {"guardian", "security"} for x in r["shared_routing_tags"]))

    def test_duplicate_body_detection(self):
        items = [dict(self.entries[0]), dict(self.entries[1])]
        items[1]["body_sha256"] = items[0]["body_sha256"]
        self.assertEqual(overlap(items)["identical_normalized_bodies"], [[items[0]["id"], items[1]["id"]]])

    def test_missing_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                build(Path(tmp))

    def test_cli(self):
        r = subprocess.run([sys.executable, str(ROOT / "hypervideira.py"), "catalog",
                            "--search", "jogo"], capture_output=True, timeout=20)
        self.assertEqual(r.returncode, 0, r.stderr)
        report = json.loads(r.stdout)
        self.assertFalse(report["installed"])
        self.assertFalse(report["network_access"])
        self.assertIn("games", [x["id"] for x in report["entries"]])
        self.assertNotIn("instruction_bundle", report)

    def test_cli_overlap(self):
        r = subprocess.run([sys.executable, str(ROOT / "hypervideira.py"), "catalog",
                            "--overlap"], capture_output=True, timeout=20)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("identical_normalized_bodies", json.loads(r.stdout))

    def test_windows_line_endings(self):
        from unittest.mock import patch
        from scripts.harness import read_instruction

        def crlf(root, name):
            return read_instruction(root, name).replace("\r\n", "\n").replace("\n", "\r\n")

        with patch("scripts.catalog.read_instruction", side_effect=crlf):
            self.assertEqual(self.entries, build())
