import tempfile
import unittest
from pathlib import Path
from scripts import agent_runtime as runtime
from scripts.creative_profiles import plan, composition, native_project, verify_media

class CreativeProfilesTests(unittest.TestCase):
    def test_lengths(self):
        for seconds in (15,30):
            p=plan(seconds)
            self.assertEqual([s["profile"] for s in p["scenes"]],["editorial","glass-hud","theatrical"])
            self.assertEqual(sum(s["end"]-s["start"] for s in p["scenes"]),seconds)
    def test_composition(self):
        self.assertIn('data-duration="30"',composition(30))
        self.assertIn('border-radius:50%',composition(15))
        self.assertNotIn("https:",composition(15))
    def test_native(self):
        for engine in ("vmotion","motion-pro"):
            for duration in (15,30):
                p=native_project(duration,engine)
                self.assertEqual(sum(s["seconds"] for s in p["scenes"]),duration)
                self.assertEqual([s["style"] for s in p["scenes"]],["editorial","network","kinetic"])
                self.assertFalse(p["native_visual_equivalence"])
    def test_bad_duration(self):
        for v in (True,10,60):
            with self.assertRaises(ValueError): plan(v)
    def test_missing_media(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError): verify_media(15,folder)
    def test_runtime_plan(self):
        with tempfile.TemporaryDirectory() as folder:
            db=Path(folder)/"job.sqlite3"
            runtime.init(db)
            runtime.enqueue(db,"demo","a"*40,"creative-plan","15")
            r=runtime.run_one(db,"demo","a"*40,"worker")
            self.assertEqual(r["state"],"done")
            self.assertEqual(r["receipt"]["payload"]["result"]["duration"],15)
    def test_proof_requires_explicit_directory(self):
        with self.assertRaises(ValueError): runtime.dispatch("creative-proof","15")
    def test_no_invalid_capability_argument(self):
        with tempfile.TemporaryDirectory() as folder:
            db=Path(folder)/"job.sqlite3";runtime.init(db)
            with self.assertRaises(ValueError):
                runtime.enqueue(db,"demo","a"*40,"creative-plan","120")
