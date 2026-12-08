import unittest
from scripts.character_profile import DEFAULT,identity,normalize,direction
from scripts.studio_story import story_plan,stamp

class StoryTests(unittest.TestCase):
    def test_profile_identity(self):
        self.assertEqual(identity(DEFAULT),identity(dict(DEFAULT,skin=DEFAULT["skin"].lower())))
        self.assertNotEqual(identity(DEFAULT),identity(dict(DEFAULT,accessory="glasses")))
        for p in (dict(DEFAULT,shirt="url"),dict(DEFAULT,hair_style="missing"),dict(DEFAULT,extra=True)):
            with self.assertRaises(ValueError):normalize(p)
    def test_story_and_direction(self):
        p=story_plan(DEFAULT)
        self.assertEqual(p["frames"],360)
        self.assertEqual(len(p["scenes"]),6)
        self.assertEqual(p["scenes"][-1]["end"],360)
        self.assertEqual(stamp(360),"00:00:30,000")
        for s in p["scenes"]:direction(s["direction"])
        with self.assertRaises(ValueError):direction(dict(shot="bad",acting="calm"))
