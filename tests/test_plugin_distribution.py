import json
import re
import unittest
from scripts.validate import ROOT
from scripts.plugin_distribution import PLUGIN_FILES, ASSET_SHA256, valid_asset
from scripts.privacy import inspect

class PluginDistributionTests(unittest.TestCase):
    def test_inventory(self):
        root = ROOT / "plugins/hypervideiraskill"
        found = {p.relative_to(ROOT).as_posix() for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
        self.assertEqual(found, PLUGIN_FILES)
    def test_manifest_catalog(self):
        root = ROOT / "plugins/hypervideiraskill"
        first = json.loads((root/"plugin.json").read_text(encoding="utf-8"))
        second = json.loads((root/".codex-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual((first["name"], first["version"]), (second["name"], second["version"]))
        self.assertEqual(first["version"], (ROOT / "VERSION").read_text().strip())
        names = {p.parent.name for p in root.glob("skills/*/SKILL.md")}
        catalog = "".join((root/"references"/f).read_text(encoding="utf-8") for f in ("catalog.md","expansion-3.4.md","expansion-3.5.md","expansion-3.6.md"))
        self.assertEqual(len(names), 100)
        self.assertEqual(set(re.findall(r"\*\*([a-z0-9-]+)\*\*", catalog)), names)
    def test_images(self):
        for name in ASSET_SHA256:
            self.assertTrue(valid_asset(ROOT/name, name))
    def test_plugin_reference_scope(self):
        url = "https:" + "//central.tripangle.com.br/llms.txt"
        self.assertIn("unapproved_url", inspect(url))
        self.assertEqual(inspect(url, plugin_source=True), set())
        self.assertIn("unapproved_url", inspect(url+"?private=1", plugin_source=True))
