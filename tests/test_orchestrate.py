import copy
import json
import unittest
from scripts.orchestrate import STAGES, BUSINESS_FUNCTIONS, plan, review_state, business_route
from scripts.validate import ROOT

class OrchestratorTests(unittest.TestCase):
    def setUp(self):
        report = json.loads((ROOT / "examples/qa-example.json").read_text())
        self.state = {"schema": 1, "revision": report["revision"],
                      "profile": report["profile"], "quality_report": report,
                      "stages": {name: {"status": "pass", "evidence": "Synthetic fixture, not verification."} for name, _, _ in STAGES}}

    def test_route_and_no_execution(self):
        result = plan("jogo mobile")
        self.assertIn("games", result["modules"])
        self.assertIn("quality", result["modules"])
        self.assertFalse(result["automatic_execution"])
        self.assertEqual(result["external_actions"], "not_authorized")

    def test_creative_profile(self):
        self.assertEqual(plan("animação")["quality_profile"], "creative-motion")

    def test_task_not_echoed(self):
        self.assertNotIn("private demo phrase", json.dumps(plan("private demo phrase")))

    def test_complete(self):
        self.assertEqual(review_state(self.state)["decision"], "READY_FOR_HUMAN_REVIEW")

    def test_failed_stage(self):
        self.state["stages"]["security"]["status"] = "fail"
        self.assertEqual(review_state(self.state)["decision"], "NO-GO")

    def test_unverified_stage(self):
        self.state["stages"]["verification"]["status"] = "not_verified"
        self.assertEqual(review_state(self.state)["decision"], "NO-GO")

    def test_missing_stage(self):
        del self.state["stages"]["review"]
        self.assertEqual(review_state(self.state)["decision"], "NO-GO")

    def test_empty_evidence(self):
        self.state["stages"]["review"]["evidence"] = ""
        self.assertEqual(review_state(self.state)["decision"], "NO-GO")

    def test_revision_mismatch(self):
        self.state["revision"] = "different"
        self.assertEqual(review_state(self.state)["decision"], "NO-GO")

    def test_quality_failure(self):
        self.state["quality_report"]["gates"]["security"]["status"] = "fail"
        self.assertEqual(review_state(self.state)["decision"], "NO-GO")

    def test_profile_mismatch(self):
        self.state["profile"] = "general"
        self.assertEqual(review_state(self.state)["decision"], "NO-GO")

    def test_untrusted_evidence_not_echoed(self):
        self.state["stages"]["review"]["evidence"] = "private sample"
        self.assertNotIn("private sample", json.dumps(review_state(self.state)))

    def test_business_routes_reuse_existing_skills(self):
        for function in BUSINESS_FUNCTIONS:
            with self.subTest(function=function):
                result = plan("private demo phrase", function)
                route = result["business_route"]
                self.assertEqual(function, route["function"])
                self.assertTrue(route["review_required"])
                self.assertFalse(route["runtime_verified"])
                self.assertFalse(result["automatic_execution"])
                self.assertEqual(result["external_actions"], "not_authorized")
                self.assertNotIn("private demo phrase", json.dumps(result))
                self.assertEqual(len(route["specialist_candidates"]), len(set(route["specialist_candidates"])))
                for skill in route["specialist_candidates"]:
                    self.assertTrue((ROOT / "plugins" / "hypervideiraskill" / "skills" / skill / "SKILL.md").is_file())

    def test_partial_domains_not_certified(self):
        for function in ("people", "procurement", "finance"):
            self.assertEqual(business_route(function)["coverage"], "partial")

    def test_unknown_business_function_rejected(self):
        with self.assertRaises(ValueError):
            business_route("unknown")

    def test_default_plan_unchanged(self):
        self.assertNotIn("business_route", plan("jogo mobile"))

    def test_review_gate_still_blocks(self):
        plan("synthetic campaign", "marketing")
        self.state["stages"]["review"]["status"] = "not_verified"
        self.assertEqual(review_state(self.state)["decision"], "NO-GO")
