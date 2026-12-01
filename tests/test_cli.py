import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from scripts.validate import ROOT
from scripts.quality_gate import evaluate
from scripts.orchestrate import review_state

class CliTests(unittest.TestCase):
    def invoke(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "hypervideira.py"), *args],
                              cwd=ROOT, text=True, capture_output=True, timeout=20)

    def test_version(self):
        result = self.invoke("--version")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), (ROOT / "VERSION").read_text().strip())

    def test_doctor(self):
        result = self.invoke("doctor")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["guardian"], "not_integrated")
        self.assertEqual(report["release"], "not_authorized")

    def test_route(self):
        result = self.invoke("route", "jogo mobile")
        self.assertEqual(result.returncode, 0)
        self.assertIn("games", json.loads(result.stdout)["modules"])

    def test_plan(self):
        result = self.invoke("plan", "--task", "mobile game")
        self.assertEqual(result.returncode, 0)
        self.assertFalse(json.loads(result.stdout)["automatic_execution"])

    def test_qa_negative(self):
        result = self.invoke("qa", "templates/qa-report.json")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["decision"], "NO-GO")

    def test_qa_fixture(self):
        self.assertEqual(self.invoke("qa", "examples/qa-example.json").returncode, 0)

    def test_invalid_command(self):
        self.assertEqual(self.invoke("unknown").returncode, 2)

    def test_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "a.py").write_text("x = 1")
            result = self.invoke("audit", tmp)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout)["counts"]["hashed_files"], 1)

    def test_memory_help(self):
        self.assertEqual(self.invoke("memory", "--help").returncode, 0)

    def test_invalid_schema_boolean(self):
        self.assertTrue(evaluate({"schema": True}))

    def test_malformed_stage_status(self):
        from scripts.orchestrate import STAGES
        state = {"schema": 1, "revision": "fixture", "stages": {
            name: {"status": [], "evidence": "Synthetic"} for name, _, _ in STAGES}}
        self.assertEqual(review_state(state)["decision"], "NO-GO")

    def test_oversized_qa(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp, "report.json")
            report.write_bytes(b"x" * (1024 * 1024 + 1))
            result = self.invoke("qa", str(report))
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stdout)["decision"], "NO-GO")
