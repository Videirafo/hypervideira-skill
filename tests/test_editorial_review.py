import unittest
from scripts.editorial_review import assess, revision, REQUIRED_GATES

class EditorialReviewTests(unittest.TestCase):
    def fixture(self):
        content = {"format": "vertical-video", "brief": "Synthetic tutorial",
                   "audience": "Demo audience", "brand_profile": "Demo",
                   "destination": "Local preview", "asset_hashes": ["a" * 64]}
        return {"schema": 1, "content": content,
                "review": {"revision": revision(content), "decision": "approved",
                           "gates": {g: {"status": "pass", "evidence": "Synthetic fixture"}
                                     for g in REQUIRED_GATES}}}

    def test_ready_never_authorizes_publishing(self):
        r = assess(self.fixture())
        self.assertEqual(r["decision"], "READY_FOR_HUMAN_RELEASE_REVIEW")
        self.assertEqual(r["external_actions"], "not_authorized")
        self.assertFalse(r["automatic_execution"])

    def test_edit_invalidates_review(self):
        s = self.fixture()
        s["content"]["asset_hashes"] = ["b" * 64]
        self.assertIn("missing_or_stale_review", assess(s)["blockers"])

    def test_each_gate_required(self):
        for gate in REQUIRED_GATES:
            s = self.fixture()
            s["review"]["gates"].pop(gate)
            self.assertIn("unverified_" + gate, assess(s)["blockers"])

    def test_missing_approval(self):
        s = self.fixture()
        s["review"]["decision"] = "pending"
        self.assertEqual(assess(s)["decision"], "NO-GO")

    def test_invalid_inputs(self):
        for s in (None, [], {"schema": True}, {"schema": 1, "content": []}):
            self.assertEqual(assess(s)["decision"], "NO-GO")

    def test_invalid_assets(self):
        s = self.fixture()
        s["content"]["asset_hashes"] = ["unverified"]
        s["review"]["revision"] = revision(s["content"])
        self.assertIn("missing_or_invalid_assets", assess(s)["blockers"])

    def test_formats(self):
        for fmt in ("carousel", "animated-carousel", "vertical-video", "long-video"):
            s = self.fixture()
            s["content"]["format"] = fmt
            s["review"]["revision"] = revision(s["content"])
            self.assertFalse(assess(s)["blockers"])

    def test_malformed_format(self):
        s = self.fixture()
        s["content"]["format"] = []
        s["review"]["revision"] = revision(s["content"])
        self.assertIn("invalid_format", assess(s)["blockers"])