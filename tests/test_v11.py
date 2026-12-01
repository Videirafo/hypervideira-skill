import copy
import json
import unittest
from scripts.route import route
from scripts.quality_gate import evaluate
from scripts.validate import ROOT

class V11Tests(unittest.TestCase):
    def setUp(self):
        self.report = json.loads((ROOT / "examples/qa-example.json").read_text())
    def test_route(self):
        self.assertIn("games", route("jogo mobile"))
        self.assertIn("mobile", route("jogo mobile"))
        self.assertIn("security", route("jogo mobile"))
        self.assertIn("quality", route(""))
    def test_accent(self):
        self.assertIn("creative-motion", route("animação"))
    def test_valid_fixture(self):
        self.assertEqual(evaluate(self.report), [])
    def test_fail_closed(self):
        for status in ("fail", "not_verified", "not_applicable", "other"):
            report = copy.deepcopy(self.report)
            report["gates"]["identity"]["status"] = status
            self.assertTrue(evaluate(report))
    def test_missing_gate(self):
        del self.report["gates"]["security"]
        self.assertTrue(evaluate(self.report))
    def test_empty_evidence(self):
        self.report["gates"]["tests"]["evidence"] = ""
        self.assertTrue(evaluate(self.report))
    def test_invalid_report(self):
        self.assertTrue(evaluate([]))
    def test_unknown_gate(self):
        self.report["gates"]["unknown"] = {}
        self.assertTrue(evaluate(self.report))
    def test_unfilled_template(self):
        self.assertTrue(evaluate(json.loads((ROOT / "templates/qa-report.json").read_text())))
