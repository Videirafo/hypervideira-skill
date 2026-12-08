import unittest
from scripts.video_engine import select


def engine(name, **changes):
    return dict({"id": name, "version": "fixture-v1", "mode": "local",
                 "cost_cents": 0, "available": True, "license_ok": True,
                 "hardware_ok": True, "benchmark_ok": True}, **changes)


class VideoEngineTests(unittest.TestCase):
    def test_historical_svg_only(self):
        result = select({"task": "historical-svg", "engines": [engine("wan"), engine("svg")]})
        self.assertEqual(result["selected"], "svg")
        self.assertEqual(result["rejected"][0]["reasons"], ["unsupported_task"])
        self.assertFalse(result["automatic_execution"])

    def test_missing_and_unknown_evidence(self):
        record = engine("wan", hardware_ok=None, cost_cents=None)
        del record["license_ok"]
        result = select({"task": "generative", "engines": [record]})
        self.assertEqual(result["decision"], "NO-GO")
        self.assertEqual(set(result["rejected"][0]["reasons"]),
                         {"unknown_cost", "hardware_ok", "license_ok"})

    def test_local_first_and_remote_consent(self):
        local = engine("ltx")
        remote = engine("wan", mode="remote")
        self.assertEqual(select({"task": "generative", "engines": [remote, local]})["eligible"], ["ltx"])
        self.assertEqual(select({"task": "generative", "allow_remote": True,
                                 "engines": [remote, local]})["eligible"], ["ltx", "wan"])

    def test_budget_and_boolean_types(self):
        for cost in (1, True, -1):
            self.assertIsNone(select({"task": "export", "engines": [engine("ffmpeg", cost_cents=cost)]})["selected"])
        with self.assertRaises(ValueError):
            select({"task": "export", "budget_cents": True, "engines": []})

    def test_duplicates_and_unknown_task(self):
        with self.assertRaises(ValueError):
            select({"task": "motion", "engines": [engine("svg"), engine("svg")]})
        with self.assertRaises(ValueError):
            select({"task": "other", "engines": []})

    def test_remote_historical_never_allowed(self):
        self.assertIsNone(select({"task": "historical-svg", "allow_remote": True,
                                  "engines": [engine("svg", mode="remote")]})["selected"])
