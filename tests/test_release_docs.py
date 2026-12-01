"""Keep the prepared version and command documentation synchronized."""
import re
import unittest
from hypervideira import COMMANDS
from scripts.validate import ROOT
from scripts.catalog import build

class ReleaseDocsTests(unittest.TestCase):
    def test_version_changelog(self):
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertRegex(version, r"^[0-9]+\.[0-9]+\.[0-9]+$")
        self.assertIn("## " + version, changelog)
        self.assertTrue(all(e["toolkit_version"] == version for e in build()))

    def test_bilingual_command_coverage(self):
        expected = {"doctor", "validate", "route", *COMMANDS}
        for filename in ("README.md", "README.pt-BR.md"):
            with self.subTest(filename=filename):
                content = (ROOT / filename).read_text(encoding="utf-8")
                table = re.search(r"## (?:Commands|Comandos)\n\n(.*?)(?:\n\n)", content, re.S)
                self.assertIsNotNone(table)
                commands = set()
                for row in table.group(1).splitlines()[2:]:
                    commands.update(x.strip() for x in row.split("|")[1].split("/"))
                self.assertEqual(commands, expected)

    def test_documented_relative_links(self):
        for filename in ("README.md", "README.pt-BR.md"):
            content = (ROOT / filename).read_text(encoding="utf-8")
            for path in re.findall(r"\]\(([a-zA-Z0-9_./-]+\.md)\)", content):
                self.assertTrue((ROOT / path).is_file(), path)
