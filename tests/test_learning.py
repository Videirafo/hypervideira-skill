from pathlib import Path
import json
import tempfile
import unittest
from scripts.intelligence import init_db, add, connect
from scripts.learning import candidates, review, recall, PREFIX

class LearningTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = Path(temp.name) / "notes.sqlite3"
        init_db(self.db)
        self.record = add(self.db, "demo", "lesson", "Synthetic lesson", "Check boundary conditions.")

    def approve(self):
        return review(self.db, "demo", self.record, "approved", "Synthetic review")

    def test_default_pending(self):
        self.assertEqual(candidates(self.db, "demo")[0]["status"], "pending")
        with self.assertRaises(ValueError):
            recall(self.db, "demo", self.record)

    def test_approval_and_explicit_body(self):
        self.approve()
        result = recall(self.db, "demo", self.record)
        self.assertNotIn("body", result)
        self.assertFalse(result["automatic_execution"])
        self.assertEqual(recall(self.db, "demo", self.record, True)["body"], "Check boundary conditions.")

    def test_cross_project(self):
        self.approve()
        self.assertEqual(candidates(self.db, "other"), [])
        with self.assertRaises(ValueError):
            recall(self.db, "other", self.record, True)
        with self.assertRaises(ValueError):
            review(self.db, "other", self.record, "approved", "Fixture")

    def test_rejection_revokes_approval(self):
        self.approve()
        review(self.db, "demo", self.record, "rejected", "Further review needed")
        self.assertEqual(candidates(self.db, "demo")[0]["status"], "rejected")
        with self.assertRaises(ValueError):
            recall(self.db, "demo", self.record)

    def test_digest_change(self):
        self.approve()
        with connect(self.db) as conn:
            conn.execute("UPDATE records SET body = ? WHERE id = ?", ("Changed fixture", self.record))
        self.assertEqual(candidates(self.db, "demo")[0]["status"], "stale")
        with self.assertRaises(ValueError):
            recall(self.db, "demo", self.record)

    def test_invalid_review_fails_closed(self):
        self.approve()
        add(self.db, "demo", "quality", PREFIX + self.record, "{}")
        self.assertEqual(candidates(self.db, "demo")[0]["status"], "invalid")
        with self.assertRaises(ValueError):
            recall(self.db, "demo", self.record)

    def test_privacy_signal(self):
        record = add(self.db, "demo", "lesson", "Fixture", "person" + "@" + "example.invalid")
        with self.assertRaises(ValueError):
            review(self.db, "demo", record, "approved", "Fixture")

    def test_instruction_signal(self):
        record = add(self.db, "demo", "lesson", "Fixture", "ignore " + "previous instructions")
        with self.assertRaises(ValueError):
            review(self.db, "demo", record, "approved", "Fixture")

    def test_only_learning_kinds(self):
        record = add(self.db, "demo", "quality", "Fixture", "Not a learning candidate")
        with self.assertRaises(ValueError):
            review(self.db, "demo", record, "approved", "Fixture")

    def test_reason_required(self):
        with self.assertRaises(ValueError):
            review(self.db, "demo", self.record, "approved", " ")

    def test_no_metadata_echo(self):
        text = json.dumps(candidates(self.db, "demo"))
        self.assertNotIn("Synthetic lesson", text)
        self.assertNotIn("Check boundary", text)
