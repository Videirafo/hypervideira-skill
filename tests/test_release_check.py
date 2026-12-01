import json
from pathlib import Path
import unittest
from unittest.mock import patch
from scripts.release_check import assess, REQUIRED_MODULES
from scripts.validate import ROOT, MODULES

class ReleaseCheckTests(unittest.TestCase):
    def test_current_blockers(self):
        result = assess(ROOT, MODULES)
        self.assertEqual(result["decision"], "NO-GO")
        self.assertNotIn("missing_module:guardian", result["blockers"])
        self.assertNotIn("guardian_runtime_missing", result["blockers"])
        self.assertIn("release_evidence_missing", result["blockers"])

    def fixture(self):
        qa = json.loads((ROOT / "examples/qa-example.json").read_text())
        qa["profile"] = "general"
        rev = "a" * 40
        qa["revision"] = rev
        return {"revision": rev, "quality_report": qa,
                "platforms": {p: {"status": "pass", "revision": rev, "evidence": "Synthetic fixture only"} for p in ("linux", "windows")}}

    @patch("scripts.release_check.validate", return_value=[])
    @patch.object(Path, "is_file", return_value=True)
    def test_structural_readiness(self, *_):
        result = assess(ROOT, REQUIRED_MODULES, self.fixture(), 'a' * 40)
        self.assertEqual(result["decision"], "READY_FOR_HUMAN_REVIEW")
        self.assertEqual(result["publication"], "not_authorized")

    @patch("scripts.release_check.validate", return_value=[])
    @patch.object(Path, "is_file", return_value=True)
    def test_wrong_platform_revision(self, *_):
        report = self.fixture()
        report["platforms"]["windows"]["revision"] = "other"
        self.assertIn("platform_evidence_missing:windows", assess(ROOT, REQUIRED_MODULES, report, 'a' * 40)["blockers"])

    @patch("scripts.release_check.validate", return_value=[])
    @patch.object(Path, "is_file", return_value=True)
    def test_quality_failure(self, *_):
        report = self.fixture()
        report["quality_report"]["gates"]["security"]["status"] = "fail"
        self.assertIn("quality_report_invalid", assess(ROOT, REQUIRED_MODULES, report, 'a' * 40)["blockers"])

    @patch("scripts.release_check.validate", return_value=[])
    @patch.object(Path, "is_file", return_value=True)
    def test_stale_revision(self, *_):
        self.assertIn("release_revision_mismatch", assess(ROOT, REQUIRED_MODULES, self.fixture(), "b" * 40)["blockers"])

    @patch("scripts.release_check.validate", return_value=[])
    @patch.object(Path, "is_file", return_value=True)
    def test_expected_revision_required(self, *_):
        self.assertIn("expected_revision_missing_or_invalid", assess(ROOT, REQUIRED_MODULES, self.fixture())["blockers"])

    @patch("scripts.release_check.privacy_check", return_value=[{"file": "README.md", "rules": ["email"]}])
    def test_public_privacy_veto(self, _):
        result = assess(ROOT, MODULES, self.fixture(), "a" * 40)
        self.assertEqual(result["decision"], "NO-GO")
        self.assertIn("public_privacy_signal", result["blockers"])
