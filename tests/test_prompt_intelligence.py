import json
import subprocess
import sys
import unittest
from scripts.prompt_intelligence import load_catalog, compose, evaluate, CHECKS, ROOT
from scripts.route import route

class PromptTests(unittest.TestCase):
    def test_catalog(self):
        data = load_catalog()
        self.assertEqual(len(data["source"]["categories"]), 24)
        self.assertEqual(len(data["patterns"]), 24)
        self.assertEqual(data["source"]["confirmed_duplicate_pages"], [["social", "influencer"]])

    def test_engineering(self):
        report = compose("corrigir bug python e executar terminal", "engineering")
        self.assertIn("engineering", report["patterns"])
        self.assertIn("tool-evidence", report["patterns"])
        self.assertFalse(report["automatic_execution"])

    def test_creative(self):
        self.assertIn("storyboard", compose("roteiro vídeo storyboard", "creative")["patterns"])

    def test_saas(self):
        self.assertIn("jtbd", compose("produto saas cliente", "saas")["patterns"])

    def test_game(self):
        self.assertIn("games", compose("jogo gameplay", "game")["patterns"])

    def test_no_echo(self):
        marker = "uniqueprivateexample"
        result = compose(marker)
        self.assertNotIn(marker, json.dumps(result))
        self.assertEqual(result["patterns"], ["facts"])

    def test_deterministic(self):
        self.assertEqual(compose("vídeo"), compose("video"))

    def test_invalid(self):
        for task in ("", "!", "x" * 4001, None):
            with self.assertRaises(ValueError):
                compose(task)
        with self.assertRaises(ValueError):
            compose("task", limit=True)

    def test_review_fails_closed(self):
        for report in (None, {}, {"revision": "example", "checks": {"scope": {"status": "pass", "evidence": "fixture"}}}):
            self.assertEqual(evaluate(report)["decision"], "NO-GO")

    def test_review_never_certifies_execution(self):
        report = {"revision": "fixture", "checks": {name: {"status": "pass", "evidence": "synthetic fixture"} for name in CHECKS}}
        result = evaluate(report)
        self.assertEqual(result["decision"], "READY_FOR_INDEPENDENT_REVIEW")
        self.assertFalse(result["execution_verified"])

    def test_route(self):
        self.assertIn("prompt-intelligence", route("engenharia de prompts"))

    def test_cli(self):
        r = subprocess.run([sys.executable, str(ROOT / "hypervideira.py"), "prompt", "compose", "--task", "jogo"], capture_output=True, timeout=20)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("games", json.loads(r.stdout)["patterns"])
