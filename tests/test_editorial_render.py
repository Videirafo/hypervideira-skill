import unittest
from scripts.editorial_render import build_args
from scripts.editorial_review import revision

class RenderTests(unittest.TestCase):
    def job(self):
        c={"format":"vertical-video","brief":"Example: [unsafe]","width":1080,"height":1920}
        return {"content":c,"job_id":revision(c),"cost_ceiling":0,"dispatch":"not_authorized"}
    def test_args(self):
        args=build_args(self.job(),6,"arial.ttf","out.mp4")
        self.assertIn("color=c=0x14202B:s=1080x1920:r=30:d=6",args)
        self.assertIn("-an",args)
        self.assertNotIn("[unsafe]",args[args.index("-vf")+1])
    def test_stale(self):
        j=self.job()
        j["content"]["brief"]="changed"
        with self.assertRaises(ValueError):
            build_args(j,6,"arial.ttf","out.mp4")
    def test_bounds(self):
        with self.assertRaises(ValueError):
            build_args(self.job(),31,"arial.ttf","out.mp4")
    def test_voice(self):
        args=build_args(self.job(),6,"arial.ttf","out.mp4","voice.wav")
        self.assertIn("1:a:0",args)
        self.assertNotIn("-an",args)
    def test_style_variation(self):
        from scripts.editorial_render import STYLES
        self.assertEqual(len(STYLES),6)
        args = build_args(self.job(),6,"arial.ttf","out.mp4",style="minimal")
        self.assertIn("color=c=0xF2EFE9:s=1080x1920:r=30:d=6",args)
        with self.assertRaises(ValueError):
            build_args(self.job(),6,"arial.ttf","out.mp4",style="unknown")

    def test_motion_layers(self):
        a=build_args(self.job(),6,"arial.ttf","out.mp4",motion="layered")
        vf=a[a.index("-vf")+1]
        self.assertIn("exp(-6*t)",vf)
        self.assertIn("max(0,t-0.45)",vf)
        self.assertIn("min(1,t/6)",vf)
        with self.assertRaises(ValueError):
            build_args(self.job(),6,"arial.ttf","out.mp4",motion="arbitrary")
