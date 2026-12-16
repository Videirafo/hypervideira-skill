import tempfile
import unittest
from pathlib import Path
from scripts import agent_runtime as r
from scripts import creative_production as p

class ProductionTests(unittest.TestCase):
    def test_formats(self):
        self.assertEqual(p.format_spec("15-vertical"),(15,1080,1920))
        self.assertEqual(p.format_spec("30-landscape"),(30,1920,1080))
        for v in (True,"60-vertical","../../x"):
            with self.assertRaises(ValueError):p.format_spec(v)
    def test_portrait(self):
        self.assertIn('data-width="540" data-height="960"',p.portrait_html(15))
        self.assertIn('data-duration="15"',p.portrait_html(15))
    def test_srt_rounding(self):
        self.assertEqual(p.stamp(1.123),"00:00:01,123")
        self.assertEqual(p.stamp(61.9996),"00:01:02,000")
    def test_no_operator_config(self):
        with self.assertRaises(ValueError):r.dispatch("creative-render","15-vertical")
    def test_explicit_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"queue.sqlite3";r.init(db)
            with self.assertRaises(ValueError):r.enqueue(db,"demo","a"*40,"creative-render","shell")
    def test_render_lease(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"queue.sqlite3";r.init(db)
            r.enqueue(db,"demo","a"*40,"creative-render","15-vertical")
            claim=r.claim(db,"demo","a"*40,"worker",lambda:100)
            self.assertIsNotNone(claim)
            self.assertIsNone(r.claim(db,"demo","a"*40,"worker2",lambda:180))
    def test_private_root(self):
        from scripts.validate import ROOT
        with self.assertRaises(ValueError):p.private_root(ROOT)
    def test_missing_tools(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):p.produce("15-vertical",tmp,piper=None,model=None,font=None)
    def test_no_unknown_voice_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);model=root/"voice.onnx";model.write_bytes(b"synthetic")
            (root/"voice.onnx.json").write_text('{"language":{"code":"en_US"}}')
            with self.assertRaises(ValueError):p.make_audio(root,15,model,model,model)
