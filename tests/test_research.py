import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from scripts.research import assess, TOPICS, STRATEGIES, read_report
from scripts.validate import ROOT

REV = "a" * 40

class ResearchTests(unittest.TestCase):
    def fixture(self):
        return {"schema": 1, "revision": REV, "objective": "Improve fictional project",
                "sources": [{"id": "s1", "kind": "local", "locator": "src/demo.py",
                             "observed_on": "2026-01-01", "finding": "Synthetic observation"}],
                "topics": {k: {"status": "reviewed", "rationale": "Synthetic review", "sources": ["s1"]} for k in TOPICS},
                "options": {k: {"tradeoff": "Synthetic comparison", "sources": ["s1"]} for k in STRATEGIES},
                "selected": "reuse", "decision_rationale": "Synthetic selection", "unknowns": []}

    def test_complete(self):
        r = assess(self.fixture(), REV)
        self.assertEqual(r["decision"], "READY_FOR_HUMAN_REVIEW")
        self.assertEqual(r["source_authenticity"], "not_verified")
        self.assertFalse(r["network_access"])

    def test_revision(self):
        self.assertIn("revision_mismatch", assess(self.fixture(), "b" * 40)["blockers"])

    def test_unknown_source(self):
        r = self.fixture()
        r["topics"]["existing_code"]["sources"] = ["s2"]
        self.assertIn("missing_topic_evidence:existing_code", assess(r, REV)["blockers"])

    def test_duplicate_source(self):
        r = self.fixture()
        r["sources"] *= 2
        self.assertIn("invalid_or_duplicate_source", assess(r, REV)["blockers"])

    def test_no_alternative(self):
        r = self.fixture()
        del r["options"]["adapt"]
        self.assertIn("option_set_mismatch", assess(r, REV)["blockers"])

    def test_mandatory_risk_review(self):
        r = self.fixture()
        r["topics"]["risks"]["status"] = "not_applicable"
        self.assertIn("mandatory_topic_skipped:risks", assess(r, REV)["blockers"])

    def test_unknown_blocks(self):
        r = self.fixture()
        r["unknowns"] = [{"description": "Synthetic uncertainty", "blocking": True}]
        self.assertIn("blocking_unknown", assess(r, REV)["blockers"])

    def test_missing_evidence(self):
        r = self.fixture()
        r["options"]["build"]["sources"] = []
        self.assertIn("incomplete_option:build", assess(r, REV)["blockers"])

    def test_bad_date(self):
        r = self.fixture()
        r["sources"][0]["observed_on"] = "unknown"
        self.assertIn("invalid_or_duplicate_source", assess(r, REV)["blockers"])

    def test_untrusted_locator(self):
        r = self.fixture()
        r["sources"][0].update(kind="external", locator="file:" + "//fixture")
        self.assertIn("invalid_or_duplicate_source", assess(r, REV)["blockers"])

    def test_no_private_echo(self):
        r = self.fixture()
        r["objective"] = "Synthetic private marker"
        self.assertNotIn(r["objective"], json.dumps(assess(r, REV)))

    def test_template_blocks(self):
        r = read_report(ROOT / "templates/research-report.json")
        self.assertEqual(assess(r, REV)["decision"], "NO-GO")

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "research.json"
            p.write_text(json.dumps(self.fixture()), encoding="utf-8")
            r = subprocess.run([sys.executable, str(ROOT / "hypervideira.py"), "research",
                                "--report", str(p), "--revision", REV], capture_output=True, timeout=20)
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_checkpoint_research_integration(self):
        state = json.loads((ROOT / "templates/workflow-state.json").read_text(encoding="utf-8"))
        state["revision"] = REV
        state["quality_report"]["revision"] = REV
        for name in ("discovery", "design", "security"):
            state["stages"][name] = {"status": "pass", "evidence": "Synthetic fixture"}
        for name in ("scope", "security", "privacy", "cost"):
            state["quality_report"]["gates"][name] = {"status": "pass", "evidence": "Synthetic fixture"}
        with tempfile.TemporaryDirectory() as tmp:
            sp = Path(tmp) / "state.json"
            rp = Path(tmp) / "research.json"
            sp.write_text(json.dumps(state), encoding="utf-8")
            report = self.fixture()
            cmd = [sys.executable, str(ROOT / "hypervideira.py"), "checkpoint",
                   "--event", "before-implementation", "--state", str(sp),
                   "--revision", REV, "--research", str(rp)]
            rp.write_text(json.dumps(report), encoding="utf-8")
            good = subprocess.run(cmd, capture_output=True, timeout=20)
            self.assertEqual(good.returncode, 0, good.stderr)
            report["unknowns"] = [{"description": "Synthetic unknown", "blocking": True}]
            rp.write_text(json.dumps(report), encoding="utf-8")
            bad = subprocess.run(cmd, capture_output=True, timeout=20)
            self.assertEqual(bad.returncode, 1)
            self.assertIn("research_review_incomplete", json.loads(bad.stdout)["blockers"])
