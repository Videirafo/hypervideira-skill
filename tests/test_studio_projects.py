import tempfile
import unittest
from pathlib import Path
from scripts.character_profile import DEFAULT
from scripts.studio_templates import compile_template,validate_story
from scripts.studio_projects import Studio
from scripts.studio_live import stage

class StudioProjectTests(unittest.TestCase):
    def test_templates(self):
        for kind in ("advertisement","documentary","animation"):
            p=compile_template(kind,DEFAULT,["Uma fala."]*6)
            self.assertEqual(validate_story(p),p)
            self.assertEqual(p["frames"],360)
            self.assertEqual(p["scenes"][-1]["end"],360)
        with self.assertRaises(ValueError):compile_template("animation",DEFAULT,["x"])
    def test_registry(self):
        with tempfile.TemporaryDirectory() as d:
            s=Studio(d);p=compile_template("animation",DEFAULT,["Uma fala."]*6)
            key=s.create("Example",p);s.close()
            s=Studio(d);self.assertEqual(s.get(key)["plan"],p)
            self.assertEqual(s.get(key)["state"],"draft")
            with self.assertRaises(ValueError):s.transition(key,"ready","review","invalid")
            with self.assertRaises(ValueError):s.get("../bad")
            s.close()
    def test_editor_import(self):
        with tempfile.TemporaryDirectory() as d:
            s=Studio(d);payload=dict(schema=1,template="documentary",profile=DEFAULT,lines=["Uma fala."]*6)
            key=s.import_project("Imported",payload)
            self.assertEqual(s.get(key)["plan"]["template"],"documentary")
            with self.assertRaises(ValueError):s.import_project("Bad",dict(payload,extra=True))
            s.close()
    def test_worker_zero_cost(self):
        with tempfile.TemporaryDirectory() as d:
            s=Studio(d)
            w=dict(id="local",approved=True,h264=True,cost_cents=0,free_bytes=2**30,ram_bytes=2**30,benchmark_fps=10)
            s.register_worker(w);s.register_worker(dict(w,id="paid",cost_cents=1,benchmark_fps=100))
            self.assertEqual(s.recommend_worker()["worker"],"local")
            self.assertFalse(s.recommend_worker()["dispatch"]);s.close()
    def test_stage_version(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"package.json").write_text('{"version":"0"}')
            with self.assertRaises(ValueError):stage(p,p/"editor")
