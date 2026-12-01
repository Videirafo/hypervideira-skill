import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from scripts.checkpoints import assess, EVENTS, STAGE_NAMES
from scripts.validate import ROOT

REV = "a" * 40

class CheckpointTests(unittest.TestCase):
    def fixture(self, event):
        state = json.loads((ROOT / "templates/workflow-state.json").read_text(encoding="utf-8"))
        state["revision"] = REV
        report = state["quality_report"]
        report["revision"] = REV
        for name in STAGE_NAMES[:EVENTS[event]]:
            state["stages"][name] = {"status": "pass", "evidence": "Synthetic fixture"}
        if EVENTS[event] >= 5:
            report["gates"] = json.loads((ROOT / "examples/qa-example.json").read_text(encoding="utf-8"))["gates"]
        else:
            for name in ("scope", "security", "privacy", "cost"):
                report["gates"][name] = {"status": "pass", "evidence": "Synthetic fixture"}
        return state

    def test_each_event(self):
        for event in EVENTS:
            with self.subTest(event=event):
                result = assess(event, self.fixture(event), REV)
                self.assertEqual(result["decision"], "READY_FOR_HUMAN_REVIEW", result)
                self.assertEqual(result["external_actions"], "not_authorized")

    def test_stale_revision(self):
        result = assess("before-release", self.fixture("before-release"), "b" * 40)
        self.assertIn("revision_mismatch", result["blockers"])

    def test_no_implementation_without_security(self):
        state = self.fixture("before-implementation")
        state["stages"]["security"]["status"] = "not_verified"
        self.assertEqual(assess("before-implementation", state, REV)["decision"], "NO-GO")

    def test_missing_early_privacy(self):
        state = self.fixture("before-implementation")
        state["quality_report"]["gates"]["privacy"]["status"] = "not_verified"
        self.assertIn("pending_early_gate:privacy", assess("before-implementation", state, REV)["blockers"])

    def test_future_failure_blocks(self):
        state = self.fixture("before-implementation")
        state["stages"]["verification"]["status"] = "fail"
        self.assertIn("failed_stage:verification", assess("before-implementation", state, REV)["blockers"])

    def test_evidence_required(self):
        state = self.fixture("before-review")
        state["stages"]["verification"]["evidence"] = " "
        self.assertIn("missing_stage_evidence:verification", assess("before-review", state, REV)["blockers"])

    def test_tests_mandatory_at_review(self):
        state = self.fixture("before-review")
        state["quality_report"]["gates"]["tests"]["status"] = "not_verified"
        self.assertIn("quality_report_failed", assess("before-review", state, REV)["blockers"])

    def test_release_review_required(self):
        state = self.fixture("after-review")
        self.assertIn("release_review_incomplete", assess("before-release", state, REV)["blockers"])

    def test_bad_status(self):
        state = self.fixture("before-implementation")
        state["stages"]["design"]["status"] = []
        self.assertIn("invalid_stage:design", assess("before-implementation", state, REV)["blockers"])

    def test_quality_revision_mismatch(self):
        state = self.fixture("before-release")
        state["quality_report"]["revision"] = "b" * 40
        self.assertIn("quality_scope_mismatch", assess("before-release", state, REV)["blockers"])

    def test_no_evidence_echo(self):
        state = self.fixture("before-release")
        state["stages"]["design"]["evidence"] = "private synthetic marker"
        self.assertNotIn("private synthetic marker", json.dumps(assess("before-release", state, REV)))

    def test_cli_rejects_incomplete_template(self):
        r = subprocess.run([sys.executable, str(ROOT / "hypervideira.py"), "checkpoint",
                            "--event", "before-release", "--state", str(ROOT / "templates/workflow-state.json"),
                            "--revision", REV], capture_output=True, timeout=20)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(json.loads(r.stdout)["decision"], "NO-GO")

    def test_cli_accepts_complete_fixture(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "state.json"
            p.write_text(json.dumps(self.fixture("before-release")), encoding="utf-8")
            r = subprocess.run([sys.executable, str(ROOT / "hypervideira.py"), "checkpoint",
                                "--event", "before-release", "--state", str(p),
                                "--revision", REV], capture_output=True, timeout=20)
            self.assertEqual(r.returncode, 0)
            self.assertEqual(json.loads(r.stdout)["decision"], "READY_FOR_HUMAN_REVIEW")
