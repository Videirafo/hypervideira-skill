import hashlib
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
import tempfile
import unittest
from scripts.guardian import review
from scripts.finding_review import parse_records

class FindingReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / "source"
        self.root.mkdir()
        self.file = self.root / "fixture.py"
        self.file.write_text(repr("gh" + "p_" + "x" * 36), encoding="utf-8")
        self.today = datetime.now(timezone.utc).date()
        self.record = {"path": "fixture.py", "rule": "potential_secret",
                       "sha256": hashlib.sha256(self.file.read_bytes()).hexdigest(),
                       "reviewer": "fixture-reviewer", "reason": "Synthetic test data",
                       "expires": (self.today + timedelta(days=7)).isoformat()}
        self.path = self.base / "review.json"

    def save(self):
        self.path.write_text(json.dumps({"schema": 1, "records": [self.record]}), encoding="utf-8")

    def test_review_does_not_suppress(self):
        self.save()
        result = review(self.root, reviews=self.path)
        self.assertEqual(result["decision"], "NO-GO")
        self.assertEqual(result["review_annotations"]["matched"], 1)
        self.assertEqual(result["review_annotations"]["suppressed"], 0)
        self.assertNotIn(self.record["sha256"], json.dumps(result))
        self.assertNotIn(self.record["path"], json.dumps(result))
        self.assertNotIn(self.record["reviewer"], json.dumps(result))

    def test_changed_file_invalidates(self):
        self.save()
        self.file.write_text("x = 1")
        result = review(self.root, reviews=self.path)
        self.assertEqual(result["review_annotations"]["unmatched"], 1)
        self.assertEqual(result["decision"], "NO-GO")

    def test_expired_rejected(self):
        self.record["expires"] = (self.today - timedelta(days=1)).isoformat()
        self.save()
        with self.assertRaises(ValueError):
            review(self.root, reviews=self.path)

    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            parse_records({"schema": 1, "records": [self.record, self.record]})

    def test_path_traversal_rejected(self):
        self.record["path"] = "../fixture.py"
        self.save()
        with self.assertRaises(ValueError):
            review(self.root, reviews=self.path)

    def test_blank_reason_rejected(self):
        self.record["reason"] = ""
        self.save()
        with self.assertRaises(ValueError):
            review(self.root, reviews=self.path)

    def test_reviews_inside_scope_rejected(self):
        self.path = self.root / "review.json"
        self.save()
        with self.assertRaises(ValueError):
            review(self.root, reviews=self.path)

    def test_new_secret_not_suppressed(self):
        self.save()
        (self.root / "other.mjs").write_text(repr("gh" + "p_" + "y" * 36))
        result = review(self.root, reviews=self.path)
        self.assertEqual(result["decision"], "NO-GO")
        self.assertEqual(result["findings"][0]["files"], 2)
        self.assertEqual(result["review_annotations"]["matched"], 1)
