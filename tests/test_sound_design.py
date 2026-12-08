import tempfile
import unittest
from pathlib import Path
import wave
from scripts.sound_design import mix, RATE


class SoundDesignTests(unittest.TestCase):
    def test_render_is_deterministic_and_bounded(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            plan = {"fps":12,"frames":24,"events":[{"kind":"cut","frame":0},
                                                   {"kind":"whoosh","frame":12}]}
            a = mix(plan,root,root/"a.wav")
            b = mix(plan,root,root/"b.wav")
            self.assertEqual(a["sha256"], b["sha256"])
            self.assertLessEqual(a["peak"], .89)
            self.assertFalse(a["tts_generated"])
            with wave.open(str(root/"a.wav"),"rb") as f:
                self.assertEqual(f.getnframes(), RATE*2)
                self.assertEqual(f.getframerate(), RATE)
                self.assertNotEqual(f.readframes(RATE), bytes(RATE*2))
            with self.assertRaises(ValueError):
                mix(plan,root,root/"a.wav")

    def test_invalid_effects_and_duplicate(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for events in ([{"kind":"cut","frame":11}],
                           [{"kind":"cut","frame":0}]*2,
                           [{"kind":"unknown","frame":0}]):
                with self.assertRaises(ValueError):
                    mix({"fps":12,"frames":12,"events":events},root,root/"bad.wav")
            self.assertFalse((root/"bad.wav").exists())

    def test_voice_import_and_review(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            with wave.open(str(root/"voice.wav"),"wb") as f:
                f.setparams((1,2,RATE,0,"NONE","not compressed"))
                f.writeframes(bytes([0, 32])*(RATE//2))
            track={"path":"voice.wav","start":0,"role":"voice","rights_ok":True,
                   "language":"pt-BR","listening_approved":True}
            plan={"fps":12,"frames":12,"tracks":[track],"events":[{"kind":"cut","frame":0}]}
            result=mix(plan,root,root/"ok.wav")
            self.assertEqual(result["voice_tracks"],1)
            self.assertFalse(result["listening_verified_by_tool"])
            for patch in ({"listening_approved":False},{"rights_ok":False},
                          {"path":"../voice.wav"}):
                plan["tracks"]=[dict(track,**patch)]
                with self.assertRaises(ValueError):
                    mix(plan,root,root/"bad.wav")
