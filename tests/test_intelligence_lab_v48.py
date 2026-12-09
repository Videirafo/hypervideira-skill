import unittest,tempfile
from pathlib import Path
from scripts.intelligence_lab_v48 import plan,validate_draft,inspect_glb,MODEL_HASH,LINES
from scripts.capture_v48 import profile,capture
class V48(unittest.TestCase):
    def test_timeline(self):
        a={"animations":[x[0] for x in LINES],"sha256":MODEL_HASH}
        p=plan(a);self.assertEqual(p["frames"],900);self.assertEqual(validate_draft(p,a),p)
        p["shots"][2]["text"]="Nova cena.";self.assertEqual(validate_draft(p,a)["shots"][2]["text"],"Nova cena.")
        p["shots"][2]["start"]=0
        with self.assertRaises(ValueError):validate_draft(p,a)
    def test_reference_approval(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"ref.png";f.write_bytes(b"test fixture")
            with self.assertRaises(ValueError):profile(f)
            self.assertFalse(profile(f,True,jaw_width=.95)["likeness_verified"])
            with self.assertRaises(ValueError):profile(f,True,nose_scale=2)
    def test_capture_approval(self):
        with self.assertRaises(ValueError):capture("x","y","z")
    def test_asset_digest(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"asset.glb";f.write_bytes(b"invalid")
            with self.assertRaises(ValueError):inspect_glb(f)
if __name__=="__main__":unittest.main()
