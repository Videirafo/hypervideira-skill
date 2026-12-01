from pathlib import Path
import tempfile
import unittest
from scripts.harness import prepare, read_instruction, CORE
from scripts.validate import ROOT

class HarnessTests(unittest.TestCase):
    def test_mandatory_and_mobile(self):
        report = prepare("mobile game", "standard")
        self.assertEqual(report["decision"], "READY_FOR_REVIEW")
        self.assertTrue(set(CORE) <= set(report["selected_files"]))
        self.assertIn("skills/games/SKILL.md", report["selected_files"])
        self.assertIn("skills/mobile/SKILL.md", report["selected_files"])
        self.assertFalse(report["automatic_execution"])

    def test_budget_is_exact(self):
        report = prepare("mobile game", "deep")
        self.assertEqual(report["used_chars"], len(report["instruction_bundle"]))
        self.assertLessEqual(report["used_chars"], report["budget_chars"])

    def test_too_small_fails_closed(self):
        self.assertEqual(prepare("mobile game", budget=1000)["decision"], "NO-GO")

    def test_no_task_echo(self):
        task = "private synthetic task marker"
        self.assertNotIn(task, str(prepare(task)))

    def test_deterministic(self):
        self.assertEqual(prepare("SaaS CRM", "deep"), prepare("SaaS CRM", "deep"))

    def test_omission_visible(self):
        report = prepare("mobile game saas design security release code", "minimal")
        self.assertEqual(report["decision"], "REVIEW_REQUIRED")
        self.assertTrue(report["omitted_modules"])

    def test_invalid_profile_and_budget(self):
        for args in ({"profile":"unknown"}, {"budget":True}, {"budget":20001}):
            with self.assertRaises(ValueError):
                prepare("sample", **args)

    def test_unlisted_path(self):
        with self.assertRaises(ValueError):
            read_instruction(ROOT, "../sample.md")

    def test_missing_instruction(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                prepare("sample", root=Path(tmp))

    def test_line_endings_same_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            first = prepare("mobile game", "minimal")
            for name in first["selected_files"]:
                path = base / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(read_instruction(ROOT, name).replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8"))
            self.assertEqual(first["decision"], "READY_FOR_REVIEW")
            self.assertEqual(first, prepare("mobile game", "minimal", root=base))
