import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from scripts.performance import run, distribution, FULL, full_bundle
from scripts.harness import CORE
from scripts.validate import ROOT

class PerformanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = run("mobile", 5)

    def test_baseline_unique_and_complete(self):
        self.assertEqual(len(FULL), len(set(FULL)))
        self.assertTrue(set(CORE) <= set(FULL))
        self.assertEqual(self.result["baseline"]["utf8_bytes"], len(full_bundle().encode("utf-8")))

    def test_profiles(self):
        self.assertEqual(set(self.result["profiles"]), {"minimal", "standard", "deep"})
        for profile in self.result["profiles"].values():
            self.assertTrue(profile["mandatory_present"])
            self.assertGreater(profile["characters"], 0)
            self.assertGreater(profile["python_peak_traced_bytes"], 0)
            for kind in ("wall", "cpu"):
                self.assertGreaterEqual(profile[kind]["median_ms"], 0)
                self.assertGreaterEqual(profile[kind]["p95_ms"], profile[kind]["median_ms"])

    def test_reduction_formula(self):
        base = self.result["baseline"]["utf8_bytes"]
        for profile in self.result["profiles"].values():
            if profile["decision"] == "READY_FOR_REVIEW":
                self.assertEqual(profile["byte_reduction_percent"], round(100 * (1 - profile["utf8_bytes"] / base), 2))

    def test_incomplete_not_counted_as_savings(self):
        r = run("mixed", 5)["profiles"]["minimal"]
        self.assertNotEqual(r["decision"], "READY_FOR_REVIEW")
        self.assertIsNone(r["byte_reduction_percent"])
        self.assertTrue(r["omitted_modules"])

    def test_percentile(self):
        self.assertEqual(distribution(list(range(1, 21))), {"median_ms": 10.5, "p95_ms": 19})

    def test_invalid_count(self):
        for count in (True, 4, 101):
            with self.assertRaises(ValueError):
                run("mobile", count)

    def test_unknown_case(self):
        with self.assertRaises(ValueError):
            run("unknown", 5)

    def test_missing_files(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                run("mobile", 5, Path(tmp))

    def test_no_content_or_model_claim(self):
        self.assertNotIn("instruction_bundle", json.dumps(self.result))
        self.assertIsNone(self.result["token_count"])
        self.assertEqual(self.result["model_calls"], 0)
        self.assertFalse(self.result["model_quality_verified"])

    def test_cli(self):
        r = subprocess.run([sys.executable, str(ROOT / "hypervideira.py"), "performance",
                            "--case", "mobile", "--samples", "5"],
                           capture_output=True, timeout=20)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["samples"], 5)
