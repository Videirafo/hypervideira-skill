import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import skill_bench as bench


class BenchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.output = Path(tmp.name) / "output"
        self.audit = Path(tmp.name) / "audit"
        self.items = bench.inventory(bench.ROOT)

    def test_stage_is_exact_and_never_authorizes(self):
        for name in bench.SUITES:
            path, sha, package = self.items[name]
            record = {"static_pass": True, "sha256": sha, "package_sha256": package}
            dest = self.output / name
            with patch.object(bench, "collect", return_value={path: record}):
                result = bench.stage(name, self.audit, dest)
                self.assertFalse(result["runtime_pass"])
                self.assertEqual(result["cases"], 10)
                self.assertEqual((dest / name / "SKILL.md").read_bytes(), (bench.ROOT / path).read_bytes())
                self.assertEqual(json.loads((dest / name / "evals/evals.json").read_bytes())["skill_name"], name)
                with self.assertRaises(FileExistsError):
                    bench.stage(name, self.audit, dest)

    def test_no_stale_or_failed_packages(self):
        name = bench.SUITES[0]
        path, sha, pkg = self.items[name]
        for passed, package in [(False, pkg), (True, "wrong")]:
            record = {"static_pass": passed, "sha256": sha, "package_sha256": package}
            with patch.object(bench, "collect", return_value={path: record}), self.assertRaises(ValueError):
                bench.stage(name, self.audit, self.output)
            self.assertFalse(self.output.exists())

    def test_reject_incomplete_or_inconsistent_suite(self):
        name = bench.SUITES[0]
        source = bench.ROOT / "examples" / "skill-lift" / (name + ".json")
        for field, bad in [("id", "other"), ("assertions", []), ("expected_output", ""),
                           ("should_trigger", "false"), ("expected_skill", "unrelated")]:
            suite = json.loads(source.read_bytes())
            suite["evals"][0][field] = bad
            with self.subTest(field=field), self.assertRaises(ValueError):
                bench.validate_suite(name, suite)
        suite = json.loads(source.read_bytes())
        suite["evals"][-1].update(should_trigger=True, expected_skill=name)
        with self.assertRaises(ValueError):
            bench.validate_suite(name, suite)

    def test_refuse_writes_in_source_or_audit(self):
        for output in (bench.ROOT, self.audit / "subdir"):
            with self.assertRaises(ValueError):
                bench.stage(bench.SUITES[0], self.audit, output)
