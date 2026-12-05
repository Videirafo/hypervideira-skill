import unittest
from scripts.editorial_captions import remap, serialize

def plan():
    return {"schema":1,"fps":24,"durationFrames":48,
            "assets":[{"id":"v","kind":"video","durationFrames":48},
                      {"id":"a","kind":"audio","durationFrames":60}],
            "videoCuts":[{"asset":"v","start":0,"end":48,"sourceStart":0}],
            "dialogue":[{"asset":"a","speaker":"one","start":12,"end":36,"sourceStart":6}]}

class CaptionTests(unittest.TestCase):
    def test_timing(self):
        fps,cues=remap(plan(),[{"asset":"a","start":6,"end":18,"text":"Olá, ação!"}])
        self.assertEqual(cues[0]["start"],12)
        self.assertEqual(cues[0]["end"],24)
        self.assertIn("00:00:00,500 --> 00:00:01,000",serialize(fps,cues,"srt"))
        self.assertIn("00:00:00.500 --> 00:00:01.000",serialize(fps,cues,"vtt"))
        self.assertIn("Olá, ação!",serialize(fps,cues,"vtt"))

    def test_cut_inside_sentence_rejected(self):
        with self.assertRaises(ValueError):
            remap(plan(),[{"asset":"a","start":4,"end":12,"text":"hello"}])

    def test_wrong_asset(self):
        with self.assertRaises(ValueError):
            remap(plan(),[{"asset":"v","start":0,"end":12,"text":"hello"}])
