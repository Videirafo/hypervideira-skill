import tempfile
import unittest
import wave
from pathlib import Path
from importlib.util import find_spec
from scripts.design_av import compile_av, prepare_overlays, overlay_frame, srt, check_wav


def source():
    layer=dict(id="bg",x=0,y=0,width=320,height=240,opacity=1,token="bg")
    return dict(storyboard=dict(version=1,fps=30,canvas=dict(width=320,height=240),
        tokens={"bg":"#202535"},states=[dict(frame=0,layers=[layer]),dict(frame=59,layers=[layer])]),
        overlays=[dict(text="Olá",start=10,end=40,x=10,y=10,size=30,fade=5,role="caption")])


class AudioVisualTests(unittest.TestCase):
    def test_contract_and_srt(self):
        p,cues=compile_av(source())
        self.assertEqual(p["durationFrames"],60)
        self.assertEqual(srt(cues,30),"1\n00:00:00,333 --> 00:00:01,333\nOlá\n")

    def test_reject_invalid_cues(self):
        for k,v in (("end",61),("start",40),("fade",16),("x",-1),("color","url(external)"),("text","\x00")):
            data=source()
            data["overlays"][0][k]=v
            with self.subTest(k=k),self.assertRaises(ValueError):compile_av(data)

    def test_local_wav(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"voice.wav"
            with wave.open(str(p),"wb") as f:
                f.setnchannels(1);f.setsampwidth(2);f.setframerate(24000);f.writeframes(b"\x00"*48000)
            self.assertEqual(check_wav(p),1)
            with self.assertRaises(ValueError):check_wav(Path(d)/"missing.wav")

    @unittest.skipUnless(find_spec("PIL"),"optional Pillow not installed")
    def test_visual_timing_and_bounds(self):
        p,cues=compile_av(source())
        prepared=prepare_overlays(p,cues)
        self.assertEqual(overlay_frame(p,0,prepared).tobytes(),overlay_frame(p,50,prepared).tobytes())
        self.assertNotEqual(overlay_frame(p,0,prepared).tobytes(),overlay_frame(p,20,prepared).tobytes())
        cues[0]["x"]=319
        with self.assertRaises(ValueError):prepare_overlays(p,cues)
