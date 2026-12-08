import tempfile
import unittest
import shutil
from pathlib import Path
from importlib.util import find_spec
from scripts.creative_studio import demo,library,timeline,produce

class StudioTests(unittest.TestCase):
    def test_library_and_timeline(self):
        self.assertIn("beach",library()["environments"])
        t=timeline(demo()["project"])
        self.assertEqual(t["frames"],80)
        self.assertIn("cameraPro",[x["track"] for x in t["tracks"]])
        self.assertEqual(timeline(demo(True)["project"])["canvas"],{"width":1080,"height":1920})

    def test_voice_gate(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);plan=demo();plan["require_voice"]=True
            with self.assertRaises(ValueError):produce(plan,root,root/"blocked")
            self.assertFalse((root/"blocked").exists())

    @unittest.skipUnless(find_spec("PIL") and shutil.which("ffmpeg") and shutil.which("ffprobe"),"local tools optional")
    def test_complete_pipeline(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);out=root/"output"
            report=produce(demo(),root,out)
            self.assertTrue(report["quality"]["technical_pass"])
            self.assertTrue(report["render"]["audio"])
            self.assertFalse(report["voice_present"])
            self.assertFalse(report["publication_authorized"])
            self.assertTrue((out/"video.mp4").is_file())
            with self.assertRaises(ValueError):produce(demo(),root,out)
