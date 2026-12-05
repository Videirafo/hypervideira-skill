import copy
import unittest
from scripts.editorial_plan import validate
from scripts.route import route

def fixture():
    return {"schema": 1, "fps": 24, "durationFrames": 48,
            "assets": [{"id": "v", "kind": "video", "durationFrames": 72},
                       {"id": "a", "kind": "audio", "durationFrames": 60}],
            "videoCuts": [{"asset": "v", "start": 0, "end": 24, "sourceStart": 0},
                          {"asset": "v", "start": 24, "end": 48, "sourceStart": 36}],
            "dialogue": [{"asset": "a", "speaker": "one", "start": 12,
                          "end": 32, "sourceStart": 4}]}

class EditorialTests(unittest.TestCase):
    def test_audio_can_cross_cut(self):
        result = validate(fixture())
        self.assertTrue(result["valid"])
        self.assertFalse(result["rendered"])
        self.assertFalse(result["mediaVerified"])

    def test_bad_plans(self):
        for name, update in [
            ("gap", lambda p: p["videoCuts"][1].update(start=25)),
            ("overlap", lambda p: p["videoCuts"][1].update(start=23)),
            ("source", lambda p: p["videoCuts"][1].update(sourceStart=60)),
            ("unknown", lambda p: p["dialogue"][0].update(asset="x")),
            ("type", lambda p: p.update(fps=True)),
            ("wrong kind", lambda p: p["videoCuts"][0].update(asset="a")),
            ("duplicate", lambda p: p["assets"].append(copy.deepcopy(p["assets"][0]))),
            ("speech overlap", lambda p: p["dialogue"].append(
                {"asset": "a", "speaker": "two", "start": 20, "end": 35, "sourceStart": 0})),
        ]:
            with self.subTest(name=name):
                p = fixture()
                update(p)
                with self.assertRaises(ValueError):
                    validate(p)

    def test_route(self):
        for task in ("anúncio UGC", "Whisper", "motion editorial", "character sheet"):
            self.assertIn("creative-motion", route(task))
        self.assertNotIn("creative-motion", route("corrigir SQL"))
