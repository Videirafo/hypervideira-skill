import hashlib
import json
import subprocess
import sys
import unittest
from unittest.mock import patch
from scripts.adapters import render, catalog, TARGETS
from scripts.validate import ROOT

class AdapterTests(unittest.TestCase):
    def test_catalog(self):
        expected = {"codex", "claude-code", "opencode", "vscode", "generic", "cursor",
                    "copilot", "gemini-cli", "hermes", "openclaw", "pi", "chatgpt"}
        self.assertEqual({c["client"] for c in catalog()}, expected)
        for row in catalog():
            if row["suggested_path"] is None:
                self.assertEqual(row["activation"], "manual_reference")
        self.assertEqual(TARGETS["codex"], "AGENTS.md")
        self.assertEqual(TARGETS["opencode"], "AGENTS.md")
        self.assertEqual(TARGETS["claude-code"], "CLAUDE.md")
        self.assertEqual(TARGETS["vscode"], ".github/copilot-instructions.md")

    def test_all_clients(self):
        for client in TARGETS:
            with self.subTest(client=client):
                r = render(client, "mobile game")
                self.assertEqual(r["decision"], "READY_FOR_HUMAN_REVIEW")
                self.assertFalse(r["installed"])
                self.assertFalse(r["native_runtime_verified"])
                self.assertIn("skills/security/SKILL.md", r["selected_files"])
                self.assertIn("skills/quality/SKILL.md", r["selected_files"])

    def test_cursor_header(self):
        r = render("cursor", "mobile game")
        self.assertTrue(r["content"].startswith("---\n"))
        self.assertIn("alwaysApply: false", r["content"].split("---")[1])
        self.assertEqual(r["suggested_path"], ".cursor/rules/hypervideira.mdc")

    def test_content_digest(self):
        r = render("codex", "mobile game")
        self.assertEqual(r["sha256"], hashlib.sha256(r["content"].encode("utf-8")).hexdigest())
        self.assertEqual(r["content_chars"], len(r["content"]))

    def test_task_not_echoed(self):
        task = "private synthetic marker"
        self.assertNotIn(task, json.dumps(render("generic", task)))

    def test_generic_no_path(self):
        self.assertIsNone(render("generic", "software")["suggested_path"])

    def test_context_missing(self):
        r = render("cursor", "mobile game", budget=1000)
        self.assertEqual(r["decision"], "NO-GO")
        self.assertNotIn("content", r)

    def test_omission_blocks_export(self):
        r = render("codex", "mobile game saas design security release code", "minimal")
        self.assertEqual(r["decision"], "NO-GO")
        self.assertEqual(r["reason"], "incomplete_selected_context")
        self.assertNotIn("content", r)

    @patch("scripts.adapters.inspect", return_value={"email"})
    def test_privacy_blocks(self, _):
        r = render("generic", "software")
        self.assertEqual(r["reason"], "public_privacy_signal")
        self.assertNotIn("content", r)

    def test_unknown_client(self):
        with self.assertRaises(ValueError):
            render("invalid", "software")

    def invoke(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "hypervideira.py"), "adapter", *args],
                              cwd=ROOT, capture_output=True, timeout=20)

    def test_cli_list(self):
        r = self.invoke("--list")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(json.loads(r.stdout), catalog())

    def test_cli_markdown(self):
        r = self.invoke("--client", "cursor", "--task", "mobile game", "--format", "markdown")
        self.assertEqual(r.returncode, 0)
        self.assertTrue(r.stdout.decode("utf-8").startswith("---\n"))

    def test_cli_blocked_markdown(self):
        r = self.invoke("--client", "codex", "--task", "mobile game", "--budget", "1000", "--format", "markdown")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stdout, b"")
