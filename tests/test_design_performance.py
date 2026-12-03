import copy
import tempfile
import unittest
import wave
import struct
from pathlib import Path
from importlib.util import find_spec
from scripts.design_performance import (EMOTIONS,POSES,validate_performance,amplitude_wav,sample_performance,arm_pose)
from scripts.design_director import direct_script
from scripts.design_world import build_world
from scripts.design_av import compile_av,overlay_frame


class PerformanceTests(unittest.TestCase):
    def project(self):
        p=direct_script(["Apresentador narrador no estúdio TikTok","Professor na escola"])
        p["performances"]=[dict(start=w["start"],end=w["end"],emotion="happy",pose="welcome")
                           for w in p["worlds"] if w["character"]!="none"]
        return p

    def test_contract(self):
        p=self.project();compiled,_=compile_av(p)
        self.assertEqual(len(validate_performance(p["performances"],p["worlds"],compiled["durationFrames"])),2)
        for patch in ({"emotion":"unknown"},{"pose":"unknown"},{"end":49},{"start":-1}):
            bad=copy.deepcopy(p);bad["performances"][0].update(patch)
            with self.subTest(patch=patch),self.assertRaises(ValueError):compile_av(bad)
        with self.assertRaises(ValueError):compile_av({**p,"voiceMotion":"yes"})

    def test_amplitude(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"voice.wav"
            with wave.open(str(path),"wb") as f:
                f.setnchannels(1);f.setsampwidth(2);f.setframerate(24000)
                f.writeframes(struct.pack("<h",0)*1000+struct.pack("<h",12000)*1000+struct.pack("<h",0)*1000)
            env=amplitude_wav(path,24,4)
            self.assertEqual(env[0],0);self.assertGreater(env[1],.5)
            self.assertEqual(env[2:], [0,0])
            self.assertEqual(sample_performance(self.project()["performances"],1,env)["mouth"],env[1])

    def test_poses_and_faces(self):
        world=self.project()["worlds"][0]
        self.assertEqual(len(EMOTIONS),6);self.assertEqual(len(POSES),8)
        for pose in POSES:
            for emotion in EMOTIONS:
                d=build_world(world,360,640,.5,True,dict(pose=pose,emotion=emotion,mouth=.7))
                self.assertIn('data-layer="mouth"',d.svg())
        self.assertNotEqual(arm_pose("point",1,0),arm_pose("rest",1,0))

    @unittest.skipUnless(find_spec("PIL"),"Pillow optional")
    def test_visible_voice_motion(self):
        p=self.project();compiled,_=compile_av(p)
        a=overlay_frame(compiled,5,[],p["worlds"],p["shots"],p["performances"],[0]*96)
        b=overlay_frame(compiled,5,[],p["worlds"],p["shots"],p["performances"],[1]*96)
        self.assertTrue(a.tobytes()!=b.tobytes())
        for i in range(compiled["durationFrames"]):
            self.assertEqual(overlay_frame(compiled,i,[],p["worlds"],p["shots"],p["performances"],[.6]*96).size,(360,640))
