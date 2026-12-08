import unittest
import shutil
import tempfile
from pathlib import Path
from importlib.util import find_spec
from scripts.design_world import DEFAULT, build_world, plan_script
from scripts.world_engine_pro import validate_pro, enhanced_world
from scripts.design_av import compile_av, overlay_frame, render_av


def settings(**kw):
    return dict({"start":0,"lighting":"sunset","weather":"rain","particles":12,
                 "seed":7,"foreground":True,"propMotion":"float"},**kw)


class WorldProTests(unittest.TestCase):
    def setUp(self):
        self.world=dict(start=0,end=48,**{**DEFAULT,"environment":"beach","character":"host","object":"book"})

    def test_deterministic_and_depth(self):
        s=validate_pro([settings()],[self.world])[0]
        a=enhanced_world(self.world,s,360,640,.25,True)
        b=enhanced_world(self.world,s,360,640,.25,True)
        self.assertEqual(a.svg(),b.svg())
        self.assertNotEqual(a.svg(),enhanced_world(self.world,s,360,640,.5,True).svg())
        self.assertIn("weather-near",a.svg())
        self.assertIn("pro-foreground",a.svg())
        groups=[v[3] for v in a.shapes]
        self.assertLess(groups.index("weather-far"),groups.index("head"))
        self.assertGreater(groups.index("weather-near"),groups.index("head"))
        self.assertIn("pro-shadow",groups)
        old=build_world(self.world,360,640,.25,True)
        self.assertEqual([v for v in a.shapes if v[3]=="head"],
                         [v for v in old.shapes if v[3]=="head"])

    def test_reject_invalid_tracks(self):
        for s in (settings(start=1),settings(particles=61),settings(weather="clear"),
                  settings(seed=True),settings(propMotion="unknown")):
            with self.assertRaises(ValueError):
                validate_pro([s],[self.world])
        with self.assertRaises(ValueError):
            validate_pro([settings()],[dict(self.world,environment="clinic")])
        with self.assertRaises(ValueError):
            validate_pro([settings()],[dict(self.world,object="none")])

    @unittest.skipUnless(find_spec("PIL"),"Pillow optional")
    def test_renderer_opt_in(self):
        project=plan_script(["praia"],fps=24,seconds=2)
        project["worlds"]=[self.world]
        project["worldPro"]=[settings()]
        p,cues=compile_av(project)
        old=overlay_frame(p,12,cues,project["worlds"])
        enhanced=overlay_frame(p,12,cues,project["worlds"],world_pro=project["worldPro"])
        self.assertEqual(old.size,enhanced.size)
        self.assertNotEqual(old.tobytes(),enhanced.tobytes())
        with self.assertRaises(ValueError):
            compile_av(dict(project,worldPro=[settings(start=3)]))

    @unittest.skipUnless(find_spec("PIL") and shutil.which("ffmpeg") and shutil.which("ffprobe"),"local rendering tools optional")
    def test_render_actual_mp4(self):
        project=plan_script(["praia","floresta"],fps=12,seconds=1)
        project["worlds"]=[dict(self.world,end=12),dict(self.world,start=12,end=24,environment="forest")]
        project["worldPro"]=[settings(),settings(start=12,lighting="night",weather="snow")]
        project["shots"]=[dict(start=0,camera="parallax",transition="cut",frames=0,identityLock=True),
                          dict(start=12,camera="push",transition="dissolve",frames=3,identityLock=True)]
        with tempfile.TemporaryDirectory() as folder:
            output=Path(folder)/"scene.mp4"
            report=render_av(project,output)
            self.assertEqual(report["worldPro"],2)
            self.assertGreater(output.stat().st_size,0)
