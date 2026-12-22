import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from skill_selector import catalog, select, compatibility_matrix, agent_profile, AGENT_PROFILES

class SelectorTests(unittest.TestCase):
    def test_count(self):
        self.assertEqual(len(catalog()), 100)
    def test_explicit(self):
        self.assertEqual(select(skill="knowledge-curation")["skills"][0]["name"], "knowledge-curation")
    def test_alias_pt(self):
        self.assertEqual(select(query="teste de isolamento multi tenant")["skills"][0]["name"], "tenant-isolation-testing")
    def test_alias_en(self):
        self.assertEqual(select(query="game economy")["skills"][0]["name"], "game-economy-balance")
    def test_accents(self):
        self.assertEqual(select(query="Conciliação financeira")["skills"][0]["name"], "event-reconciliation")
    def test_empty_match(self):
        self.assertEqual(select(query="zzqxzzq")["decision"], "NEEDS_REVIEW")
    def test_no_execution(self):
        result = select(query="publicação segura")
        for key in ("automatic_execution", "network_access", "authorization_granted"):
            self.assertFalse(result[key])
    def test_limit(self):
        self.assertEqual(len(select(query="game economy design tokens", limit=1)["skills"]), 1)
    def test_unknown(self):
        with self.assertRaises(ValueError): select(skill="missing")
    def test_invalid(self):
        for kwargs in ({"limit":4,"query":"game"}, {"query":"x"*501}, {"query":"x","skill":"mobile-game"}):
            with self.assertRaises(ValueError): select(**kwargs)
    def test_no_query_echo(self):
        self.assertNotIn("synthetic marker xyz", str(select(query="synthetic marker xyz")))
    def test_repeatable(self):
        self.assertEqual(select(query="design tokens"), select(query="design tokens"))

    def test_matrix_candidate_only(self):
        matrix = compatibility_matrix()
        self.assertEqual(matrix["skills"], 100)
        self.assertEqual(len(matrix["agents"]), 10)
        self.assertEqual({row["agent"] for row in matrix["agents"]}, set(AGENT_PROFILES))
        for row in matrix["agents"]:
            for key in ("native_loader_verified", "runtime_verified", "security_verified", "ready_for_execution"):
                self.assertFalse(row[key])
            self.assertEqual(row["decision"], "REVIEW_ONLY")

    def test_agent_specific_selection(self):
        for agent in AGENT_PROFILES:
            result = select(skill="knowledge-curation", agent=agent)
            self.assertEqual(result["skills"][0]["name"], "knowledge-curation")
            self.assertEqual(result["agent_profile"]["agent"], agent)
            self.assertFalse(result["agent_profile"]["ready_for_execution"])

    def test_alias_and_unknown(self):
        self.assertEqual(agent_profile("claude")["agent"], "claude-code")
        self.assertEqual(agent_profile("copilot-cli")["agent"], "copilot")
        with self.assertRaises(ValueError):
            select(skill="knowledge-curation", agent="unknown")
