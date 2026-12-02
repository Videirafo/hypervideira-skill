import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from scripts.creative_validator import evaluate, load_project, MAX_BYTES
from scripts.validate import ROOT

class CreativeValidatorTests(unittest.TestCase):
    def setUp(self):
        self.project = load_project(ROOT / "examples/creative-project.json")

    def codes(self):
        report = evaluate(self.project)
        self.assertEqual(report["decision"], "NO-GO")
        return {error["code"] for error in report["errors"]}

    def test_valid_and_round_trip(self):
        report = evaluate(json.loads(json.dumps(self.project)))
        self.assertEqual(report["decision"], "STRUCTURE_PASS")
        for key in ("render_verified", "asset_contents_verified", "license_verified",
                    "sync_verified", "automatic_execution"):
            self.assertIs(report[key], False)

    def test_schema_boolean_and_unknown(self):
        self.project["schema"] = True
        self.assertIn("UNSUPPORTED_SCHEMA", self.codes())
        self.project["unexpected"] = True
        self.assertIn("INVALID_FIELDS", self.codes())

    def test_duplicate_assets(self):
        self.project["assets"].append(copy.deepcopy(self.project["assets"][0]))
        self.assertIn("INVALID_OR_DUPLICATE_ID", self.codes())

    def test_unsafe_paths(self):
        for value in ("../a", "/tmp/a", "C:/a", "https:" + "//example.invalid/asset", "a/../../b",
                      "a\\b", "CON.svg", "a/NUL", "a//b", "a/%2e%2e", "a."):
            with self.subTest(value=value):
                self.project["assets"][0]["path"] = value
                self.assertIn("UNSAFE_ASSET_PATH", self.codes())

    def test_wrong_kind_and_missing_reference(self):
        self.project["scenes"][0]["audio"][0]["asset"] = "hero"
        self.project["scenes"][0]["layers"][0]["asset"] = "missing"
        self.assertIn("INVALID_ASSET_REFERENCE", self.codes())

    def test_gap_and_coverage(self):
        self.project["scenes"][0]["start"] = 1
        self.project["duration_frames"] = 100
        self.assertTrue({"SCENE_GAP_OR_OVERLAP", "TIMELINE_COVERAGE"} <= self.codes())

    def test_keyframes_and_zoom(self):
        self.project["scenes"][0]["camera"][1]["frame"] = 0
        self.project["scenes"][0]["camera"][0]["zoom"] = float("inf")
        self.assertTrue({"KEYFRAME_ORDER_OR_RANGE", "INVALID_CAMERA_VALUE"} <= self.codes())

    def test_caption_overlap_and_bounds(self):
        self.project["scenes"][0]["captions"].append({"start": 1, "end": 3, "text": "overlap"})
        self.project["scenes"][0]["audio"][0]["end"] = 61
        self.assertTrue({"CAPTION_OVERLAP_OR_ORDER", "INVALID_INTERVAL"} <= self.codes())

    def test_malformed_types(self):
        self.project["scenes"][0]["layers"][0]["asset"] = []
        self.project["assets"][0]["kind"] = {}
        self.project["scenes"][0]["camera"][0]["x"] = []
        self.assertTrue({"INVALID_KIND", "INVALID_CAMERA_VALUE", "INVALID_ASSET_REFERENCE"} <= self.codes())

    def test_budget_and_empty_scene_list(self):
        self.project["fps"] = 1
        self.project["duration_frames"] = 3601
        self.project["scenes"] = []
        self.assertTrue({"DURATION_LIMIT", "INVALID_ARRAY"} <= self.codes())

    def test_json_reader_rejects_duplicates_nonfinite_and_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "input.json"
            for data in (b'{"schema":1,"schema":2}', b'{"x":NaN}', b'x'*(MAX_BYTES+1)):
                path.write_bytes(data)
                with self.assertRaises(ValueError):
                    load_project(path)

    def test_cli_pass_and_fail(self):
        def run(path):
            return subprocess.run([sys.executable, str(ROOT / "hypervideira.py"),
                                   "creative-validate", str(path)], capture_output=True, text=True, timeout=20)
        result = run(ROOT / "examples/creative-project.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["decision"], "STRUCTURE_PASS")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            path.write_text('{"x":NaN}', encoding="utf-8")
            result = run(path)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stdout)["decision"], "NO-GO")
