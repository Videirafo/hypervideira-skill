import math
import tempfile
import unittest
import wave
from pathlib import Path
from scripts.rig_ik import solve
from scripts.portable_rig import build_rig
from scripts.sound_design import mix

class Generation3Tests(unittest.TestCase):
    def test_ik(self):
        a,b,clamped=solve((0,0),(1,1),1,1)
        self.assertFalse(clamped)
        self.assertAlmostEqual(math.dist((0,0),a),1)
        self.assertAlmostEqual(math.dist(a,b),1)
        self.assertAlmostEqual(math.dist(b,(1,1)),0)
        self.assertTrue(solve((0,0),(5,0),1,1)[2])
    def test_environments_and_lights(self):
        for env in ("studio","forest","city"):
            g=build_rig(env)
            self.assertEqual(len(g["extensions"]["KHR_lights_punctual"]["lights"]),3)
            self.assertIn("expression",[a["name"] for a in g["animations"]])
    def test_stereo_pan(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);dest=root/"stereo.wav"
            r=mix({"fps":12,"frames":12,"channels":2,"events":[{"kind":"chime","frame":0,"pan":-1,"gain":.6}]},root,dest)
            self.assertEqual(r["channels"],2)
            with wave.open(str(dest),"rb") as f:
                self.assertEqual(f.getnchannels(),2)
                data=f.readframes(f.getnframes())
            self.assertTrue(any(data[i] or data[i+1] for i in range(0,len(data),4)))
            self.assertTrue(all(data[i:i+2]==b"\x00\x00" for i in range(2,len(data),4)))
    def test_unapproved_voice_only_preview(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            with wave.open(str(root/"voice.wav"),"wb") as f:
                f.setparams((1,2,48000,0,"NONE","not compressed"));f.writeframes(bytes([0,16])*48000)
            plan={"fps":12,"frames":12,"tracks":[{"role":"voice","path":"voice.wav","start":0,"gain":.5,"rights_ok":True,"language":"pt-BR","listening_approved":False}]}
            with self.assertRaises(ValueError):mix(plan,root,root/"blocked.wav")
            self.assertTrue(mix(plan,root,root/"preview.wav",preview=True)["preview_only"])
