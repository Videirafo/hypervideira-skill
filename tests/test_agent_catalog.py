import hashlib
import subprocess
import tempfile
import unittest
from pathlib import Path
from scripts.agent_catalog import AGENTS, catalog

class AgentCatalogTest(unittest.TestCase):
    def test_evidence_is_agent_specific_and_invalidated_by_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q", tmp], check=True)
            skill = root / "SKILL.md"
            skill.write_text("---\nname: example\ndescription: Test\n---\ntest", encoding="utf-8")
            subprocess.run(["git", "-C", tmp, "add", "SKILL.md"], check=True)
            self.assertEqual(set(catalog(root, {})), set(AGENTS))
            self.assertEqual(len(catalog(root, {})["codex"]["blocked"]), 1)
            evidence = {"SKILL.md": {"codex": {
                "sha256": hashlib.sha256(skill.read_bytes()).hexdigest(),
                "mode": "native", "static_pass": True, "runtime_pass": True,
                "security_pass": True, "evidence_ref": "test-fixture"
            }}}
            self.assertEqual(len(catalog(root, evidence)["codex"]["available"]), 1)
            self.assertEqual(len(catalog(root, evidence)["pi"]["available"]), 0)
            skill.write_text("---\nname: example\ndescription: Test\n---\nchanged", encoding="utf-8")
            self.assertEqual(len(catalog(root, evidence)["codex"]["available"]), 0)

if __name__ == "__main__":
    unittest.main()
