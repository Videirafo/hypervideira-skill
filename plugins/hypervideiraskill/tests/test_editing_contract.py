import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from editing_contract import preflight, unique

def fixture():
    return {"schema":1,"fps":30,"source_frames":300,"profile":"editorial",
        "keep":[{"start":0,"end":90},{"start":120,"end":300}],
        "scenes":[{"start":0,"end":90,"type":"camera"},{"start":90,"end":270,"type":"hud"}],
        "captions":[{"start":0,"end":90},{"start":90,"end":180}],
        "lettering":[{"start":30,"end":60,"equivalent_caption":True},
                     {"start":110,"end":150,"equivalent_caption":False}]}

class EditingContractTests(unittest.TestCase):
    def test_exact_mapping(self):
        r=preflight(fixture())
        self.assertEqual(r["frames"],270)
        self.assertEqual(r["removed_frames"],30)
        self.assertEqual(r["mapping"][1]["output_start"],90)
    def test_caption_subtraction(self):
        self.assertEqual(preflight(fixture())["visible_captions"],
            [{"start":0,"end":30},{"start":60,"end":90},{"start":90,"end":180}])
    def test_overlap(self):
        p=fixture(); p["keep"][1]["start"]=89
        with self.assertRaises(ValueError): preflight(p)
    def test_gap(self):
        p=fixture(); p["scenes"][1]["start"]=91
        with self.assertRaises(ValueError): preflight(p)
    def test_bound(self):
        p=fixture(); p["lettering"][1]["end"]=271
        with self.assertRaises(ValueError): preflight(p)
    def test_unknown_profile(self):
        p=fixture(); p["profile"]="unknown"
        with self.assertRaises(ValueError): preflight(p)
    def test_bool_fps(self):
        p=fixture(); p["fps"]=True
        with self.assertRaises(ValueError): preflight(p)
    def test_no_approval(self):
        r=preflight(fixture())
        self.assertFalse(r["media_verified"])
        self.assertFalse(r["render_authorized"])
        self.assertFalse(r["publication_authorized"])
        self.assertTrue(all(x["status"]=="pending_evidence" for x in r["stages"]))
    def test_revision_changes(self):
        p=fixture(); q=copy.deepcopy(p); q["profile"]="glass-hud"
        self.assertNotEqual(preflight(p)["revision"],preflight(q)["revision"])
    def test_duplicate_keys(self):
        with self.assertRaises(ValueError): unique([("fps",30),("fps",24)])
    def test_non_equivalent_caption_remains(self):
        p=fixture(); p["lettering"][0]["equivalent_caption"]=False
        self.assertEqual(preflight(p)["visible_captions"],p["captions"])
