import unittest,tempfile
from pathlib import Path
from scripts.intelligence_lab_v32 import build_plan,validate_plan,reference_receipt,sound_plan
class CinemaTests(unittest.TestCase):
    def test_continuity(self):
        p=build_plan()
        self.assertEqual(validate_plan(p),p)
        self.assertEqual([(s["start"],s["end"]) for s in p["scenes"]],[(0,60),(60,120),(120,180)])
        self.assertEqual(len({s["environment"] for s in p["scenes"]}),3)
        self.assertFalse(p["publication_authorized"])
        p["scenes"][0]["end"]=59
        with self.assertRaises(ValueError):validate_plan(p)
    def test_identity(self):
        p=build_plan()
        changed=dict(p["profile"],shirt="#FFFFFF")
        self.assertNotEqual(p["identity_sha256"],build_plan(changed)["identity_sha256"])
    def test_reference_gate(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"ref.png";f.write_bytes(b"synthetic receipt only")
            with self.assertRaises(ValueError):reference_receipt(f)
            r=reference_receipt(f,True)
            self.assertFalse(r["likeness_verified"])
            self.assertEqual(build_plan(reference=r)["reference"],r)
    def test_audio_slots(self):
        a=sound_plan(build_plan(),["a.wav","b.wav","c.wav"])
        self.assertEqual([v["start"] for v in a["tracks"]],[3,63,123])
        self.assertEqual(a["channels"],2)
        self.assertEqual(len(a["events"]),6)
if __name__=="__main__":unittest.main()
