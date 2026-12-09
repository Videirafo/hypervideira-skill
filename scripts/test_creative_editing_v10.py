import unittest
from scripts.creative_editing_v10 import sample,compose,export,split_cut,LIBRARY
class TestEditorial(unittest.TestCase):
    def test_native(self):
        p=compose(sample())
        self.assertEqual(p["project"]["storyboard"]["states"][-1]["frame"],359)
        self.assertEqual(len(p["sound"]["events"]),18)
    def test_exports(self):
        p=sample()
        self.assertEqual(export(p,"vmotion-studio-bridge")["project"],export(p,"motion-pro-design-av"))
    def test_cuts(self):
        self.assertEqual(split_cut(60,8,"J",120)["audioCut"],52)
        self.assertEqual(split_cut(60,8,"L",120)["audioCut"],68)
        with self.assertRaises(ValueError):split_cut(60,80,"L",120)
    def test_no_silent_media_loss(self):
        p=sample()
        p["assets"]=[dict(id="a",path="voice.wav",rights="original")]
        with self.assertRaises(ValueError):compose(p)
    def test_no_silent_layer_loss(self):
        p=sample()
        p["scenes"][0]["layers"].insert(2,"insert")
        with self.assertRaises(ValueError):compose(p)
    def test_library(self):
        self.assertEqual(len(LIBRARY),4)
if __name__=="__main__":unittest.main()
