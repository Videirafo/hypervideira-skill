import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.council import assess, ROLES
from scripts.research import read_report
from scripts.validate import ROOT

REV = "a" * 40

class CouncilTests(unittest.TestCase):
    def fixture(self):
        return {"schema": 1, "revision": REV,
                "reviews": {role: {"status": "pass", "reviewer": "fixture-" + role,
                                   "evidence": "Synthetic evidence"} for role in ROLES},
                "findings": []}

    def test_complete(self):
        r = assess(self.fixture(), REV)
        self.assertEqual(r["decision"], "READY_FOR_HUMAN_REVIEW")
        self.assertEqual(r["roles_passed"], 5)
        self.assertFalse(r["independence_verified"])
        self.assertFalse(r["agents_launched"])

    def test_veto(self):
        for role in ROLES:
            for status in ("fail", "not_verified"):
                report = self.fixture()
                report["reviews"][role]["status"] = status
                self.assertIn("review_not_passed:" + role, assess(report, REV)["blockers"])

    def test_missing_role(self):
        report = self.fixture()
        del report["reviews"]["security"]
        self.assertIn("review_set_mismatch", assess(report, REV)["blockers"])

    def test_stale_revision(self):
        self.assertIn("revision_mismatch", assess(self.fixture(), "b" * 40)["blockers"])

    def test_missing_evidence(self):
        report = self.fixture()
        report["reviews"]["quality"]["evidence"] = ""
        self.assertIn("missing_review_evidence:quality", assess(report, REV)["blockers"])

    def test_open_finding_blocks(self):
        report = self.fixture()
        report["findings"] = [{"role": "security", "severity": "high", "status": "open",
                               "description": "Synthetic issue", "evidence": "Synthetic proof"}]
        self.assertIn("unresolved_findings", assess(report, REV)["blockers"])

    def test_resolved_finding(self):
        report = self.fixture()
        report["findings"] = [{"role": "engineering", "severity": "medium", "status": "resolved",
                               "description": "Synthetic issue", "evidence": "Synthetic retest"}]
        self.assertEqual(assess(report, REV)["decision"], "READY_FOR_HUMAN_REVIEW")

    def test_invalid_finding(self):
        report = self.fixture()
        report["findings"] = [{"role": []}]
        self.assertIn("invalid_finding", assess(report, REV)["blockers"])

    def test_same_reviewer_not_independent(self):
        report = self.fixture()
        for item in report["reviews"].values():
            item["reviewer"] = "fixture"
        result = assess(report, REV)
        self.assertEqual(result["distinct_declared_reviewers"], 1)
        self.assertFalse(result["independence_verified"])

    def test_privacy(self):
        report = self.fixture()
        report["reviews"]["product"]["evidence"] = "person" + "@" + "example.invalid"
        r = assess(report, REV)
        self.assertIn("privacy_or_security_signal", r["blockers"])
        self.assertNotIn(report["reviews"]["product"]["evidence"], json.dumps(r))

    def test_digest_changes(self):
        report = self.fixture()
        before = assess(report, REV)["sha256"]
        report["reviews"]["quality"]["evidence"] = "Another synthetic test"
        self.assertNotEqual(before, assess(report, REV)["sha256"])

    def test_template_fails_closed(self):
        self.assertEqual(assess(read_report(ROOT / "templates/council-report.json"), REV)["decision"], "NO-GO")

    def test_checkpoint_council_integration(self):
        state = read_report(ROOT / "templates/workflow-state.json")
        state["revision"] = REV
        state["quality_report"]["revision"] = REV
        for name in ("discovery", "design", "security"):
            state["stages"][name] = {"status": "pass", "evidence": "Synthetic evidence"}
        for name in ("scope", "security", "privacy", "cost"):
            state["quality_report"]["gates"][name] = {"status": "pass", "evidence": "Synthetic evidence"}
        with tempfile.TemporaryDirectory() as tmp:
            sp = Path(tmp) / "state.json"
            cp = Path(tmp) / "council.json"
            sp.write_text(json.dumps(state), encoding="utf-8")
            report = self.fixture()
            cp.write_text(json.dumps(report), encoding="utf-8")
            cmd = [sys.executable, str(ROOT / "hypervideira.py"), "checkpoint",
                   "--event", "before-implementation", "--state", str(sp),
                   "--revision", REV, "--council", str(cp)]
            good = subprocess.run(cmd, capture_output=True, timeout=20)
            self.assertEqual(good.returncode, 0, good.stderr)
            report["reviews"]["security"]["status"] = "fail"
            cp.write_text(json.dumps(report), encoding="utf-8")
            bad = subprocess.run(cmd, capture_output=True, timeout=20)
            self.assertEqual(bad.returncode, 1)
            self.assertIn("council_review_incomplete", json.loads(bad.stdout)["blockers"])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "council.json"
            p.write_text(json.dumps(self.fixture()), encoding="utf-8")
            r = subprocess.run([sys.executable, str(ROOT / "hypervideira.py"), "council",
                                "--report", str(p), "--revision", REV], capture_output=True, timeout=20)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout)["roles_passed"], 5)
