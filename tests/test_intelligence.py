import os
from pathlib import Path
import tempfile
import unittest
from scripts.intelligence import init_db, add, search, database_path
from scripts.validate import ROOT

class IntelligenceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "notes.sqlite3"
        init_db(self.db)

    def test_project_scoping(self):
        add(self.db, "alpha", "decision", "Fixture", "Use small modules")
        add(self.db, "beta", "lesson", "Fixture", "Another note")
        self.assertEqual(len(search(self.db, "alpha")), 1)
        self.assertEqual(search(self.db, "alpha")[0]["kind"], "decision")
        self.assertEqual(search(self.db, "unknown"), [])

    def test_body_opt_in(self):
        add(self.db, "alpha", "solution", "Example", "Sample detail")
        self.assertNotIn("body", search(self.db, "alpha")[0])
        self.assertEqual(search(self.db, "alpha", include_body=True)[0]["body"], "Sample detail")

    def test_search_literal(self):
        add(self.db, "alpha", "quality", "Example", "Small test")
        self.assertEqual(len(search(self.db, "alpha", "small")), 1)
        self.assertEqual(search(self.db, "alpha", "' OR 1=1 --"), [])

    def test_kind_filter(self):
        add(self.db, "alpha", "decision", "A", "Sample")
        add(self.db, "alpha", "lesson", "B", "Sample")
        self.assertEqual(len(search(self.db, "alpha", kind="lesson")), 1)

    def test_no_overwrite(self):
        add(self.db, "alpha", "decision", "A", "Sample")
        with self.assertRaises(FileExistsError):
            init_db(self.db)
        self.assertEqual(len(search(self.db, "alpha")), 1)

    def test_repo_path_refused(self):
        with self.assertRaises(ValueError):
            database_path(ROOT / "notes.sqlite3")

    def test_invalid_record(self):
        for project, kind, title, body in [("../alpha", "lesson", "A", "B"), ("alpha", "invalid", "A", "B"), ("alpha", "lesson", "", "B"), ("alpha", "lesson", "A", "x" * 16001)]:
            with self.assertRaises(ValueError):
                add(self.db, project, kind, title, body)

    def test_credential_pattern(self):
        fixture = "gh" + "p_" + "x" * 36
        with self.assertRaises(ValueError):
            add(self.db, "alpha", "lesson", "A", fixture)
        self.assertEqual(search(self.db, "alpha"), [])

    def test_link_refused(self):
        link = self.db.parent / "link.sqlite3"
        try:
            link.symlink_to(self.db)
        except (OSError, NotImplementedError):
            self.skipTest("Symbolic links unavailable")
        with self.assertRaises(ValueError):
            search(link, "alpha")

    @unittest.skipUnless(os.name == "posix", "POSIX mode bits only")
    def test_owner_permissions(self):
        self.assertEqual(self.db.stat().st_mode & 0o077, 0)
        self.db.chmod(0o644)
        with self.assertRaises(ValueError):
            search(self.db, "alpha")
