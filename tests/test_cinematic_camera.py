import unittest
import tempfile
import shutil
from pathlib import Path
from importlib.util import find_spec
from scripts.design_world import DEFAULT,build_world,plan_script
from scripts.cinematic_camera import validate_camera,sample,apply_camera,target_center
from scripts.design_av import compile_av,overlay_frame,render_av


def camera(**changes):
    return dict({"start":0,"target":"face","parallax":True,"orbit":.04,
                 "keyframes":[{"frame":0,"x":0,"y":0,"zoom":1,"easing":"linear"},
                              {"frame":11,"x":0,"y":0,"zoom":2,"easing":"smooth"}]},**changes)


class CameraProTests(unittest.TestCase):
    def setUp(self):
        self.world=dict(start=0,end=12,**{**DEFAULT,"environment":"beach","character":"host"})

    def test_keyframes_and_tracking(self):
        c=validate_camera([camera()],[self.world])[0]
        self.assertEqual(sample(c["keyframes"],0),(0,0,1))
        self.assertEqual(sample(c["keyframes"],11),(0,0,2))
        d=build_world(self.world,360,640,.4,True)
        a=apply_camera(d,c,0,12)
        self.assertEqual(a.svg(),d.svg())
        b=apply_camera(d,c,11,12)
        self.assertEqual(b.svg(),apply_camera(d,c,11,12).svg())
        self.assertNotEqual(a.svg(),b.svg())
        self.assertLess(abs(target_center(b,"face")[0]-180),1)
        for kind,xy,col,group in b.shapes:
            if group=="sky" and kind=="rect":
                self.assertLessEqual(xy[0],0)
                self.assertLessEqual(xy[1],0)
                self.assertGreaterEqual(xy[2],360)
                self.assertGreaterEqual(xy[3],640)

    def test_reject_invalid(self):
        for c in (camera(start=2),camera(orbit=.2),camera(parallax=False),
                  camera(target="object"),camera(keyframes=[]),camera(target="unknown")):
            with self.assertRaises(ValueError):
                validate_camera([c],[self.world])
        c=camera()
        c["keyframes"][1]["frame"]=10
        with self.assertRaises(ValueError):
            validate_camera([c],[self.world])

    @unittest.skipUnless(find_spec("PIL"),"Pillow optional")
    def test_opt_in_without_legacy_shot(self):
        p=plan_script(["praia"],fps=12,seconds=1)
        p["worlds"]=[self.world]
        p["cameraPro"]=[camera()]
        storyboard,cues=compile_av(p)
        old=overlay_frame(storyboard,11,cues,p["worlds"])
        new=overlay_frame(storyboard,11,cues,p["worlds"],camera_pro=p["cameraPro"])
        self.assertNotEqual(old.tobytes(),new.tobytes())

    @unittest.skipUnless(find_spec("PIL") and shutil.which("ffmpeg") and shutil.which("ffprobe"),"local tools optional")
    def test_actual_render_with_transition(self):
        p=plan_script(["praia","floresta"],fps=12,seconds=1)
        p["worlds"]=[self.world,dict(self.world,start=12,end=24,environment="forest")]
        p["cameraPro"]=[camera(),camera(start=12)]
        p["shots"]=[dict(start=0,camera="still",transition="cut",frames=0,identityLock=True),
                    dict(start=12,camera="still",transition="dissolve",frames=3,identityLock=True)]
        with tempfile.TemporaryDirectory() as folder:
            output=Path(folder)/"camera.mp4"
            report=render_av(p,output)
            self.assertEqual(report["cameraPro"],2)
            self.assertGreater(output.stat().st_size,0)
