import copy
import json
import unittest
from pathlib import Path
from validate import validate

class Tests(unittest.TestCase):
    def setUp(self):
        self.p=json.loads((Path(__file__).parent/"templates/vertical-30s.json").read_text())
    def test_templates(self):
        for f in (Path(__file__).parent/"templates").glob("*.json"):
            self.assertEqual(validate(json.loads(f.read_text())),[])
    def test_scene_gap(self):
        self.p["scenes"][1]["start"]+=1
        self.assertTrue(validate(self.p))
    def test_invalid_layers(self):
        self.p["scenes"][0]["layers"]=["caption","background"]
        self.assertTrue(validate(self.p))
    def test_invalid_asset(self):
        self.p["assets"]=[{"id":"a","path":"../secret.wav","rights":"original"}]
        self.assertTrue(validate(self.p))
    def test_review_without_media(self):
        self.p["status"]="review"
        self.assertTrue(validate(self.p))
    def test_jcut(self):
        s=self.p["scenes"][1]
        self.p["assets"]=[{"id":"v","path":"media/v.wav","rights":"original"}]
        self.p["audio"]=[{"id":"v1","assetId":"v","kind":"voice","start":s["start"]-10,"end":s["end"],"gainDb":-3}]
        self.p["jCuts"]=[{"sceneId":s["id"],"audioId":"v1","leadFrames":10}]
        self.assertEqual(validate(self.p),[])
        self.p["decupagemLocked"]=False
        self.assertTrue(validate(self.p))
    def test_sfx_unbound(self):
        self.p["assets"]=[{"id":"s","path":"media/s.wav","rights":"original"}]
        self.p["audio"]=[{"id":"s1","assetId":"s","kind":"sfx","start":10,"end":20,"triggerFrame":21,"gainDb":-18}]
        self.assertTrue(validate(self.p))
    def test_malformed(self):
        self.p["scenes"]=[None,{"id":[],"start":"a","end":False,"layers":[{}]}]
        self.assertTrue(validate(self.p))

if __name__=="__main__":
    unittest.main()
