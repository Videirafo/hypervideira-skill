import unittest
from scripts.portfolio_gate import CONTROLS, evaluate, scan_names, probe, batch

REV = "a" * 40

class PortfolioTests(unittest.TestCase):
    def report(self):
        return {"revision": REV, "controls": {key: {"status": "PASS", "evidence": "synthetic fixture", "revision": REV} for key in CONTROLS},
                "legal_review": "reviewed", "legal_evidence": "synthetic fixture", "legal_revision": REV}

    def test_names_are_not_proof(self):
        found = scan_names(["app/privacy/page.tsx", "db/rls.sql"])
        self.assertEqual(found["privacy"]["filename_signals"], 1)
        self.assertTrue(all(x["status"] == "UNKNOWN" for x in found.values()))

    def test_missing_blocks(self):
        self.assertEqual(evaluate({"revision": REV})["decision"], "NO-GO")

    def test_review_only(self):
        result = evaluate(self.report())
        self.assertEqual(result["decision"], "READY_FOR_HUMAN_REVIEW")
        self.assertEqual(result["publication"], "not_authorized")

    def test_stale_revision(self):
        r = self.report()
        r["controls"]["refunds"]["revision"] = "b" * 40
        self.assertIn("refunds", evaluate(r)["blockers"])

    def test_core_not_skippable(self):
        r = self.report()
        r["controls"]["privacy"]["status"] = "N/A"
        self.assertIn("privacy", evaluate(r)["blockers"])

    def test_failure_and_legal_review_block(self):
        r = self.report()
        r["controls"]["tracking"]["status"] = "FAIL"
        r["legal_revision"] = "b" * 40
        self.assertEqual(evaluate(r)["blockers"], ["tracking", "legal_review"])

    def test_batch_missing_checkout(self):
        report = batch([{"repo": "sample"}])
        self.assertEqual(report["repositories"][0]["status"], "NO_LOCAL_CHECKOUT")
        self.assertEqual(report["inspected"], 0)

    def test_batch_duplicates(self):
        with self.assertRaises(ValueError):
            batch([{"repo": "sample"}, {"repo": "sample"}])

    def test_probe_not_runtime_proof(self):
        self.assertFalse(probe()["runtime_verified"])
