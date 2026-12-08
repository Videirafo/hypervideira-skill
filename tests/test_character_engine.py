import unittest
from scripts.character_engine import compile_plan, sample, preview, JOINTS


def plan():
    return {"fps":12,"frames":48,"poses":[{"start":0,"end":24,"value":"walk"},
            {"start":24,"end":48,"value":"wave"}],
            "expressions":[{"start":24,"end":48,"value":"focused"}],
            "visemes":[{"start":30,"end":33,"value":"A"}]}


class CharacterEngineTests(unittest.TestCase):
    def test_determinism_and_articulation(self):
        p=compile_plan(plan())
        self.assertEqual(sample(p,4),sample(p,4))
        self.assertNotEqual(sample(p,2)["angles"],sample(p,0)["angles"])
        self.assertEqual(len(sample(p,4)["angles"]),len(JOINTS))
        self.assertEqual(sample(p,24)["angles"],sample(p,23)["angles"])

    def test_viseme_and_expression(self):
        p=compile_plan(plan())
        self.assertEqual(sample(p,30)["mouth"],(9,8))
        self.assertEqual(sample(p,33)["mouth"],(8,1))
        self.assertEqual(sample(p,30)["expression"],"focused")

    def test_html_original_and_bounded(self):
        result=preview(plan())
        for joint in JOINTS:
            self.assertEqual(result.count('id="'+joint+'"'),1)
        self.assertNotIn("<img",result)
        self.assertNotIn("fetch(",result)
        self.assertIn("requestAnimationFrame",result)

    def test_reject_bad_input(self):
        for patch in ({"frames":49},{"fps":True},{"colors":{"skin":"red"}},
                      {"visemes":[{"start":0,"end":99,"value":"A"}]}):
            with self.assertRaises(ValueError):
                compile_plan(dict(plan(),**patch))
