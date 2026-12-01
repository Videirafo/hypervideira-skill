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

    def save_classified(self, classification="synthetic_fixture", evidence="Isolated fixture test result"):
        record = dict(self.record, classification=classification, evidence=evidence)
        self.path.write_text(json.dumps({"schema": 2, "records": [record]}), encoding="utf-8")

    def test_classification_keeps_veto(self):
        self.save_classified()
        result = review(self.root, reviews=self.path)
        self.assertEqual(result["decision"], "NO-GO")
        self.assertEqual(result["triage"]["declared_classifications"], {"synthetic_fixture": 1})
        self.assertEqual(result["triage"]["unreviewed"], 0)
        self.assertEqual(result["review_annotations"]["suppressed"], 0)
        self.assertEqual(result["triage"]["evidence_authenticity"], "not_verified")
        self.assertNotIn("Isolated fixture test result", json.dumps(result))

    def test_legacy_is_not_classified_as_fixture(self):
        self.save()
        self.assertEqual(review(self.root, reviews=self.path)["triage"]["declared_classifications"],
                         {"reviewed_unspecified": 1})

    def test_unreviewed_secret_and_skipped_file(self):
        self.save_classified()
        (self.root / "other.py").write_text(repr("gh" + "p_" + "y" * 36))
        (self.root / ".env.example").write_text("EXAMPLE=true")
        result = review(self.root, reviews=self.path)
        self.assertEqual(result["triage"]["unreviewed"], 2)
        self.assertEqual(result["triage"]["unreviewed_high_priority"], 1)
        self.assertEqual(result["triage"]["uninspected_sensitive_files"], 1)
        self.assertEqual(result["decision"], "NO-GO")

    def test_changed_bytes_remove_classification(self):
        self.save_classified()
        self.file.write_text(self.file.read_text() + "\\n# changed")
        result = review(self.root, reviews=self.path)
        self.assertEqual(result["triage"]["declared_classifications"], {})
        self.assertEqual(result["review_annotations"]["unmatched"], 1)
        self.assertEqual(result["triage"]["unreviewed_high_priority"], 1)

    def test_invalid_classifications_rejected(self):
        for value in ("approved", [], None):
            self.save_classified(value)
            with self.assertRaises(ValueError):
                review(self.root, reviews=self.path)

    def test_classification_requires_evidence(self):
        self.save_classified(evidence="")
        with self.assertRaises(ValueError):
            review(self.root, reviews=self.path)

    def test_fixture_classification_only_for_secret_rule(self):
        self.record["rule"] = "privileged_container"
        self.save_classified()
        with self.assertRaises(ValueError):
            review(self.root, reviews=self.path)

    def test_no_annotation_is_unreviewed(self):
        result = review(self.root)
        self.assertEqual(result["triage"]["unreviewed_high_priority"], 1)
        self.assertEqual(result["triage"]["declared_classifications"], {})

    def test_confirmed_issue_cannot_clear_gate(self):
        self.save_classified("confirmed_issue")
        result = review(self.root, reviews=self.path)
        self.assertEqual(result["triage"]["declared_classifications"], {"confirmed_issue": 1})
        self.assertEqual(result["decision"], "NO-GO")
