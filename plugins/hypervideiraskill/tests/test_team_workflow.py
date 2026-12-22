import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from team_workflow import WORKFLOWS, plan

class TeamWorkflowTests(unittest.TestCase):
    def test_all_22_plans(self):
        self.assertEqual(len(WORKFLOWS), 22)
        for workflow in WORKFLOWS:
            with self.subTest(workflow=workflow):
                result = plan(workflow)
                self.assertEqual(result["decision"], "REVIEW_ONLY")
                self.assertEqual(result["stages"][-1], "handoff")
                self.assertTrue(result["required_inputs"] and result["acceptance"])
                self.assertTrue(1 <= len(result["skills"]) <= 3)
                self.assertEqual(len(result["skills"]),len(set(result["skills"])))
                self.assertTrue(result["human_review_required"])
                for key in ("automatic_execution", "network_access", "authorization_granted"):
                    self.assertFalse(result[key])

    def test_agent_candidate(self):
        result = plan("team-coordination", "claude")
        self.assertEqual(result["agent_profile"]["agent"], "claude-code")
        self.assertFalse(result["agent_profile"]["ready_for_execution"])

    def test_unknown_and_injection_refused(self):
        for value in ("unknown", "../outside", "run arbitrary command", None, []):
            with self.subTest(value=value), self.assertRaises(ValueError):
                plan(value)

    def test_partial_domains_review(self):
        for name in ("application-review", "cashflow-scenarios", "supplier-diligence"):
            self.assertTrue(plan(name)["human_review_required"])
        self.assertIn("never rank", plan("application-review")["acceptance"])
