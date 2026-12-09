import unittest
from scripts.creative_editing_v20 import split_dialogue,voice_plan,speaker_visemes
from scripts.editorial_plan import validate
def fixture():
    return dict(schema=1,fps=12,durationFrames=360,width=360,height=640,assets=[dict(id="video",kind="video",durationFrames=360),dict(id="a",kind="audio",durationFrames=360),dict(id="b",kind="audio",durationFrames=360)],videoCuts=[dict(asset="video",start=0,end=360,sourceStart=0)],dialogue=[dict(asset="a",speaker="a",start=0,end=120,sourceStart=12),dict(asset="b",speaker="b",start=120,end=240,sourceStart=12),dict(asset="a",speaker="a",start=240,end=360,sourceStart=12)])
class Tests(unittest.TestCase):
    def test_jcut(self):
        p=split_dialogue(fixture(),120,6,"J")
        self.assertEqual((p["dialogue"][0]["end"],p["dialogue"][1]["sourceStart"]),(114,6))
        self.assertTrue(validate(p)["valid"])
    def test_lcut(self):
        p=split_dialogue(fixture(),240,6,"L")
        self.assertEqual((p["dialogue"][1]["end"],p["dialogue"][2]["sourceStart"]),(246,18))
        self.assertTrue(validate(p)["valid"])
    def test_handles(self):
        with self.assertRaises(ValueError):split_dialogue(fixture(),120,20,"J")
    def test_voice_contract(self):
        self.assertEqual(voice_plan(12,120,[dict(start=0,end=120,text="Teste de locução.",delivery="neutral")])["language"],"pt-BR")
    def test_speaker_visemes(self):
        self.assertEqual(speaker_visemes(fixture(),{"a":[dict(start=0,end=5,phoneme="m")]}),{"a":[(0,5,"M")]})
        with self.assertRaises(ValueError):speaker_visemes(fixture(),{"a":[dict(start=121,end=125,phoneme="a")]})
if __name__=="__main__":unittest.main()
