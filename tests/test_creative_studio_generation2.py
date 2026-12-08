import tempfile
import unittest
import shutil
import wave
from pathlib import Path
from importlib.util import find_spec
from scripts.creative_studio import showcase,demo,produce,timeline
from scripts.design_performance import validate_phonemes,sample_performance
from scripts.design_av import compile_av,render_av
from scripts.sound_design import EFFECTS,effect
from scripts.design_render import preflight

class StudioSecondGenerationTests(unittest.TestCase):
    def test_showcase_contract(self):
        plan=showcase()
        t=timeline(plan["project"],True)
        self.assertEqual(t["frames"],600)
        self.assertEqual(len(plan["project"]["worlds"]),6)
        self.assertTrue(plan["segmented"])
        self.assertEqual(sum(e["kind"].endswith("-bed") for e in plan["sound"]["events"]),6)
        with self.assertRaises(ValueError):compile_av(plan["project"])

    def test_imported_phonemes(self):
        p=demo()["project"];cues=[dict(start=0,end=4,phoneme="a"),dict(start=4,end=8,phoneme="m")]
        p["phonemes"]=cues
        compile_av(p)
        v=validate_phonemes(cues,p["performances"],80)
        self.assertEqual(sample_performance(p["performances"],2,(),v)["viseme"],"A")
        self.assertEqual(sample_performance(p["performances"],5,(),v)["viseme"],"M")
        self.assertEqual(sample_performance(p["performances"],9,(),v)["viseme"],"closed")
        p["phonemes"]=[dict(start=38,end=42,phoneme="a")]
        with self.assertRaises(ValueError):compile_av(p)

    def test_synthesized_foley(self):
        for name in ("chime","splash","rustle","click","ocean-bed","club-bed"):
            values=list(effect(name,1000,3))
            self.assertEqual(values,list(effect(name,1000,3)))
            self.assertTrue(any(abs(x)>.001 for x in values))
            self.assertLessEqual(max(map(abs,values)),1)

    @unittest.skipUnless(find_spec("PIL") and shutil.which("ffmpeg") and shutil.which("ffprobe"),"local tools optional")
    def test_segmented_render_and_clean_voice_gate(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);plan=demo();plan["segmented"]=True
            report=produce(plan,root,root/"demo")
            self.assertEqual(report["render"]["segments"],2)
            self.assertTrue(report["quality"]["technical_pass"])
            plan["project"]["phonemes"]=[dict(start=0,end=4,phoneme="a")]
            with self.assertRaises(ValueError):produce(plan,root,root/"rejected")
