import unittest
import tempfile
import shutil
from pathlib import Path
from importlib.util import find_spec
from scripts.design_world import DEFAULT,plan_script
from scripts.physics_engine import validate_physics,bake_track
from scripts.design_av import compile_av,render_av,overlay_frame
from scripts.sound_design import mix


def body(**changes):
    return dict({"id":"ball","x":.5,"y":.25,"vx":0,"vy":0,
                 "radius":.06,"color":"#B8863B","bounce":.7},**changes)


def physics(**changes):
    return dict({"start":0,"gravity":3,"floor":.8,"friction":.2,"bodies":[body()]},**changes)


class PhysicsTests(unittest.TestCase):
    def setUp(self):
        self.world=dict(start=0,end=48,**DEFAULT)

    def test_gravity_bounce_determinism(self):
        p=validate_physics([physics()],[self.world],360,640,24)
        states,cues=bake_track(p,[self.world],24,48)
        self.assertEqual((states,cues),bake_track(p,[self.world],24,48))
        self.assertGreater(states[0][12][0][1],states[0][0][0][1])
        self.assertTrue(cues)
        self.assertTrue(all(.06<=frame[0][1]<=.8*640/360-.06+1e-8 for frame in states[0]))
        self.assertTrue(all(e["frame"]+12<=48 for e in cues))

    def test_pair_collision(self):
        p=physics(gravity=0,friction=0,bodies=[body(id="a",x=.25,vx=.6),
                                               body(id="b",x=.75,vx=-.6)])
        settings=validate_physics([p],[self.world],360,640,24)
        states,cues=bake_track(settings,[self.world],24,48)
        self.assertTrue(cues)
        self.assertLess(states[0][24][0][0],states[0][12][0][0])

    def test_invalid(self):
        for p in (physics(start=1),physics(gravity=True),physics(bodies=[body(x=0)]),
                  physics(bodies=[body(),body(id="other")])):
            with self.assertRaises(ValueError):
                validate_physics([p],[self.world],360,640,24)

    @unittest.skipUnless(find_spec("PIL") and shutil.which("ffmpeg") and shutil.which("ffprobe"),"local tools optional")
    def test_actual_render_and_synced_sound(self):
        project=plan_script(["praia"],fps=24,seconds=2)
        project["physics"]=[physics()]
        p,cues=compile_av(project)
        settings=validate_physics(project["physics"],project["worlds"],360,640,24)
        states,events=bake_track(settings,project["worlds"],24,48)
        old=overlay_frame(p,12,cues,project["worlds"])
        new=overlay_frame(p,12,cues,project["worlds"],physics_poses=states)
        self.assertNotEqual(old.tobytes(),new.tobytes())
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);wav=root/"impacts.wav"
            mix({"fps":24,"frames":48,"events":events},root,wav)
            output=root/"physics.mp4"
            report=render_av(project,output,audio=wav)
            self.assertEqual(report["physicsImpactEvents"],events)
            self.assertTrue(report["audio"])
            self.assertGreater(output.stat().st_size,0)
