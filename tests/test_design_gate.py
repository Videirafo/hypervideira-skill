import unittest
from pathlib import Path
from scripts.design_gate import check, SOURCES, SECTIONS
from scripts.route import route

class DesignGateTests(unittest.TestCase):
    def fixture(self):
        return "\n".join("## " + title + "\n" + ("\n".join("- " + url + " | 2026-01-01 | synthetic pattern; original adaptation; rights review required" for url in SOURCES) if title == "References" else "Synthetic example only.") for title in SECTIONS)

    def test_fixture_structure(self):
        self.assertEqual(check(self.fixture()), [])

    def test_blank_template_fails(self):
        path = Path(__file__).resolve().parents[1] / "templates/design.md"
        self.assertTrue(check(path.read_text(encoding="utf-8")))

    def test_missing_reference(self):
        self.assertTrue(check(self.fixture().replace(SOURCES[0], "omitted")))

    def test_duplicate_section(self):
        self.assertTrue(check(self.fixture() + "\n## Visual tokens\nDuplicate"))

    def test_routing(self):
        for task in ("criar site", "redesign de páginas", "dashboard", "landing page", "app mobile", "HUD de jogo", "criar interfaces"):
            with self.subTest(task=task):
                self.assertIn("ux-ui", route(task))
        self.assertNotIn("ux-ui", route("corrigir SQL"))
