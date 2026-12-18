"""Testes offline de ativação e não duplicação das referências externas."""
import tempfile
import unittest
from pathlib import Path
from scripts.external_skills import SKILLS, inventory, select

class ExternalSkillTests(unittest.TestCase):
    def test_catalog(self):
        self.assertEqual(len(SKILLS), 5)
        self.assertEqual({x["version"] for x in SKILLS.values()}, {"1.2", "1.10", "2.1", "3.1"})

    def test_individual_routes(self):
        examples = {
            "Faça um prompt de vídeo": "criar-prompts",
            "Crie slides em powerpoint": "apresentacoes-pptx",
            "Restaure esta foto": "criar-imagens",
            "Faça auditoria SEO": "otimizar-seo-geo",
            "Preciso de diagnóstico de um problema": "resolver-problemas",
        }
        for request, expected in examples.items():
            with self.subTest(request=request):
                self.assertIn(expected, select(request)["skills"])

    def test_combined_routes_without_duplicates(self):
        selected = select("Prompt para criar uma imagem e depois colocar nos slides")["skills"]
        self.assertEqual(len(selected), len(set(selected)))
        self.assertEqual(set(selected), {"criar-prompts", "criar-imagens", "apresentacoes-pptx"})

    def test_whole_words_and_negative_cases(self):
        self.assertEqual(select("endgame")["skills"], [])
        self.assertEqual(select("problemas técnicos comuns")["skills"], [])
        self.assertEqual(select("olá")["skills"], [])

    def test_anti_ia_is_reference_not_skill(self):
        report = select("Quero humanizar texto com guia anti-IA")
        self.assertEqual(report["guide"], "guia-anti-ia-padroes-llm")
        self.assertNotIn("guia-anti-ia-padroes-llm", report["skills"])

    def test_guide_in_canonical_interney_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            guide = root / 'interney' / 'ANTI_IA.md'
            guide.parent.mkdir(parents=True)
            guide.write_text('Fixture editorial', encoding='utf-8')
            self.assertTrue(inventory(root)['guide_present'])

    def test_optional_nonexecuting_inventory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertFalse(any(x["present"] for x in inventory(root)["skills"].values()))
            dest = root / "interney" / "criar-prompts"
            dest.mkdir(parents=True)
            (dest / "SKILL.md").write_text("fixture de teste", encoding="utf-8")
            self.assertTrue(inventory(root)["skills"]["criar-prompts"]["present"])

if __name__ == "__main__":
    unittest.main()
