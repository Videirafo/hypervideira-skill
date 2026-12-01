"""Cross-command qualification using fictional evidence; never real release authorization."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.catalog import build
from scripts.harness import CORE, prepare
from scripts.council import ROLES
from scripts.research import TOPICS, STRATEGIES
from scripts.validate import ROOT

REV = "a" * 40

class IntegratedWorkflowTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def cli(self, *args, expected=0, stdin=None):
        result = subprocess.run(
            [sys.executable, str(ROOT / "hypervideira.py"), *map(str, args)],
            cwd=self.root, capture_output=True, input=stdin, text=True,
            encoding="utf-8", timeout=20)
        self.assertEqual(result.returncode, expected, result.stderr)
        return json.loads(result.stdout)

    def write(self, name, payload):
        path = self.root / name
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def template(self, name):
        return json.loads((ROOT / "templates" / name).read_text(encoding="utf-8"))

    def test_catalog_context_and_all_adapters(self):
        catalog_paths = {e["path"] for e in build()} | {"AGENTS.md"}
        for task in ("jogo mobile", "saas crm", "video animation", "security audit code"):
            report = self.cli("context", "--task", task, "--profile", "deep", "--summary")
            self.assertEqual(report["decision"], "READY_FOR_REVIEW")
            self.assertTrue(set(CORE) <= set(report["selected_files"]) <= catalog_paths)
            for client in ("codex", "claude-code", "cursor", "opencode", "vscode", "generic"):
                with self.subTest(task=task, client=client):
                    preview = self.cli("adapter", "--client", client, "--task", task, "--profile", "deep")
                    self.assertEqual(preview["selected_files"], report["selected_files"])
                    self.assertEqual(preview["sha256"], hashlib.sha256(preview["content"].encode("utf-8")).hexdigest())
                    self.assertFalse(preview["installed"])
        self.assertEqual(list(self.root.iterdir()), [])

    def test_research_council_qa_release_and_recovery(self):
        state = self.template("workflow-state.json")
        state["revision"] = REV
        qa = state["quality_report"]
        qa["revision"] = REV
        for stage in state["stages"].values():
            stage.update(status="pass", evidence="Synthetic stage fixture")
        for gate in qa["gates"].values():
            gate.update(status="pass", evidence="Synthetic QA fixture")
        research = {"schema": 1, "revision": REV, "objective": "Fictional scope",
                    "sources": [{"id": "s1", "kind": "local", "locator": "demo.py",
                                 "observed_on": "2026-01-01", "finding": "Synthetic observation"}],
                    "topics": {k: {"status": "reviewed", "rationale": "Synthetic review", "sources": ["s1"]} for k in TOPICS},
                    "options": {k: {"tradeoff": "Synthetic tradeoff", "sources": ["s1"]} for k in STRATEGIES},
                    "selected": "reuse", "decision_rationale": "Synthetic decision", "unknowns": []}
        council = {"schema": 1, "revision": REV, "findings": [],
                   "reviews": {k: {"status": "pass", "reviewer": "fixture-" + k,
                                   "evidence": "Synthetic review"} for k in ROLES}}
        sp = self.write("state.json", state)
        rp = self.write("research.json", research)
        cp = self.write("council.json", council)
        args = ("checkpoint", "--event", "before-release", "--state", sp, "--revision", REV,
                "--research", rp, "--council", cp)
        self.assertEqual(self.cli(*args)["decision"], "READY_FOR_HUMAN_REVIEW")
        release = {"revision": REV, "quality_report": qa, "platforms": {
            p: {"status": "pass", "revision": REV, "evidence": "Synthetic platform fixture"}
            for p in ("linux", "windows")}}
        release_path = self.write("release.json", release)
        self.assertEqual(self.cli("release-check", "--report", release_path, "--revision", REV)["publication"], "not_authorized")
        snapshot = {"schema": 1, "project": "demo", "revision": REV, "objective": "Fictional scope",
                    "decisions": ["Keep small modules"], "completed": [{"summary": "Fixture complete", "evidence": "Synthetic evidence"}],
                    "pending": [], "constraints": ["No external changes"], "next_action": "Review results"}
        hp = self.write("handoff.json", snapshot)
        self.assertEqual(self.cli("recovery", "--snapshot", hp, "--project", "demo", "--revision", REV)["decision"], "READY_FOR_HUMAN_REVIEW")
        council["reviews"]["security"]["status"] = "fail"
        self.write("council.json", council)
        self.assertIn("council_review_incomplete", self.cli(*args, expected=1)["blockers"])
        self.assertEqual(self.cli("recovery", "--snapshot", hp, "--project", "other", "--revision", REV, expected=1)["decision"], "NO-GO")

    def test_memory_learning_recall_and_revocation(self):
        db = self.root / "notes.sqlite3"
        self.cli("memory", "--db", db, "init")
        record = self.cli("memory", "--db", db, "add", "--project", "demo",
                          "--kind", "lesson", "--title", "Fixture",
                          stdin="Use behavioral regression checks")["id"]
        learning = ("learning", "--db", db, "--project", "demo")
        self.assertEqual(self.cli(*learning, "candidates")["candidates"][0]["status"], "pending")
        self.cli(*learning, "review", "--id", record, "--decision", "approved", stdin="Synthetic review")
        self.assertEqual(self.cli(*learning, "recall", "--id", record, "--include-body")["body"], "Use behavioral regression checks")
        self.assertEqual(self.cli("learning", "--db", db, "--project", "other", "candidates")["candidates"], [])
        self.cli(*learning, "review", "--id", record, "--decision", "rejected", stdin="Synthetic revocation")
        self.assertEqual(self.cli(*learning, "candidates")["candidates"][0]["status"], "rejected")

    def test_proposal_not_automatically_registered(self):
        spec = {"schema": 1, "name": "fixture-review", "description": "Review a fictional artifact",
                "triggers": ["Inspect an artifact"], "steps": ["Review evidence"],
                "acceptance_criteria": ["Document checks"], "exclusions": ["No external changes"], "modules": ["engineering"]}
        before = self.cli("catalog")
        preview = self.cli("factory", "--spec", self.write("spec.json", spec))
        self.assertEqual(preview["decision"], "READY_FOR_HUMAN_REVIEW")
        self.assertFalse(preview["installed"])
        self.assertEqual(before, self.cli("catalog"))
        self.assertEqual(len(list(self.root.iterdir())), 1)
