import copy
import json
from pathlib import Path
import unittest
from scripts import gitmk_tier1 as t

class GitMKTier1Tests(unittest.TestCase):
    def fixture(self):
        row={"repo":"example/skills","tree":"a"*40,"path":"skills/demo/SKILL.md","blob":"b"*40,
             "bytes":21,"id":"demo","name_collision":False,"existing_name":False}
        catalog={"source":"source","snapshot_date":"date","skills":[row]}
        obs={"repo":row["repo"],"path":row["path"],"blob":row["blob"],"integrity_verified":True,
             "sha256":"c"*64,"signals":[]}
        license={"repo":row["repo"],"tree":row["tree"],"path":"LICENSE","blob":"d"*40,"sha256":"e"*64,
                 "root_text_matched":True}
        batch={"catalog_source":"source","catalog_snapshot":"date","records":[obs],"licenses":[license]}
        tree={"sha":row["tree"],"truncated":False,"tree":[{"path":row["path"],"sha":row["blob"],
              "type":"blob","mode":"100644","size":21},{"path":"LICENSE","sha":license["blob"],"type":"blob","mode":"100644"}]}
        return catalog,[batch],{row["repo"]:tree}

    def test_pilot_requires_complete_tree(self):
        c,b,trees=self.fixture()
        self.assertEqual(t.plan(c,b,trees)[0]["reasons"],[])
        trees["example/skills"]["truncated"]=True
        with self.assertRaises(ValueError): t.plan(c,b,trees)

    def test_companions_and_nested_license_block(self):
        c,b,trees=self.fixture()
        entries=trees["example/skills"]["tree"]
        entries.append({"path":"skills/demo/helper.py","type":"blob","mode":"100644","sha":"f"*40})
        entries.append({"path":"skills/LICENSE.md","type":"blob","mode":"100644","sha":"f"*40})
        reasons=t.plan(c,b,trees)[0]["reasons"]
        self.assertEqual(reasons,["companion-files","nested-license-review"])

    def test_unverified_observation_rejected(self):
        c,b,trees=self.fixture()
        b[0]["records"][0]["integrity_verified"]=False
        with self.assertRaises(ValueError): t.plan(c,b,trees)

    def test_root_license_mismatch_blocked(self):
        c,b,trees=self.fixture()
        b[0]["licenses"][0]["blob"]="0"*40
        self.assertIn("missing-root-license",t.plan(c,b,trees)[0]["reasons"])

    def test_real_public_summary(self):
        root=Path(__file__).resolve().parents[1]
        data=json.loads((root/"references/gitmk-tier1-2026-12-27.json").read_text(encoding="utf-8"))
        catalog=json.loads((root/"references/gitmk-skills.json").read_text(encoding="utf-8"))
        known={(r["repo"],r["path"]):r["blob"] for r in catalog["skills"]}
        self.assertEqual(data["catalog_total"],365)
        self.assertEqual(data["evaluated"],12)
        self.assertEqual(data["static_pass"],12)
        self.assertEqual(data["not_evaluated"],353)
        self.assertFalse(data["activation"])
        for row in data["results"]:
            self.assertEqual(known[(row["repo"],row["path"])],row["blob"])
            self.assertTrue(row["static_pass"])
            self.assertFalse(row["runtime_pass"])
            self.assertFalse(row["file_rights_verified"])
            self.assertEqual(row["incomplete_scans"],[])
