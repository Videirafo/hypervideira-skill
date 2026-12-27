import hashlib
import json
from pathlib import Path
import unittest

from scripts import gitmk_companions as g


def tree_digest(rows):
    entries = sorted(rows, key=lambda r: r["path"].encode() +
                     (b"/" if r["type"] == "tree" else b""))
    payload = b"".join(r["mode"].lstrip("0").encode()+b" "+r["path"].encode()+b"\0"+
                       bytes.fromhex(r["sha"]) for r in entries)
    return hashlib.sha1(b"tree "+str(len(payload)).encode()+b"\0"+payload).hexdigest()


class CompanionTests(unittest.TestCase):
    def fixture(self):
        repo = "example/skills"
        skill = b"---\nname: demo\ndescription: Demo\n---\n"
        manifest = '{"dependencies":{"demo-lib":"1.0.0"}}'
        license_text = "MIT License\nPermission is hereby granted, free of charge"
        def blob(path,data):
            return {"path":path,"mode":"100644","type":"blob","sha":g.git_blob(data),"size":len(data)}
        files = [blob("SKILL.md",skill),blob("package.json",manifest.encode()),blob("sample.png",b"media")]
        folder = {"path":"demo","mode":"040000","type":"tree","sha":tree_digest(files)}
        lic = blob("LICENSE",license_text.encode())
        root = {"sha":tree_digest([folder,lic]),"truncated":False,"tree":[folder,lic]}
        tree = {**root,"tree":[folder,lic,*[{**f,"path":"demo/"+f["path"]} for f in files]]}
        row = {"repo":repo,"path":"demo/SKILL.md","tree":root["sha"],"blob":files[0]["sha"],
               "id":"demo","bytes":len(skill),"name_collision":False,"existing_name":False}
        catalog={"source":"fixture","snapshot_date":"date","skills":[row],"sources":[{"repo":repo,"license":"MIT"}]}
        obs={"repo":repo,"path":row["path"],"blob":row["blob"],"integrity_verified":True,
             "sha256":hashlib.sha256(skill).hexdigest(),"signals":[]}
        license_row={"repo":repo,"tree":root["sha"],"path":"LICENSE","blob":lic["sha"],
                     "sha256":hashlib.sha256(license_text.encode()).hexdigest(),"root_text_matched":True}
        batches=[{"catalog_source":"fixture","catalog_snapshot":"date","records":[obs],"licenses":[license_row]}]
        controls=[{"repo":repo,"path":"LICENSE","content":license_text},
                  {"repo":repo,"path":"demo/package.json","content":manifest}]
        return catalog,batches,{repo:tree},{repo:root},controls

    def test_verified_fixture_inventory(self):
        j=g.audit(*self.fixture())
        self.assertTrue(j["tree_checks"]["example/skills"]["root_digest_matches"])
        self.assertEqual(j["unique_companion_paths"],2)
        self.assertEqual(j["companion_kinds"],{"manifest":1,"media":1})
        self.assertIn("dependency-closure-unverified",j["records"][0]["reasons"])
        self.assertIn("asset-rights-review",j["records"][0]["reasons"])
        self.assertFalse(j["activation"])
        self.assertFalse(j["file_rights_verified"])

    def test_subtree_tamper_rejected(self):
        c,b,t,r,o=self.fixture()
        t["example/skills"]["tree"][3]["sha"]="a"*40
        with self.assertRaises(ValueError): g.audit(c,b,t,r,o)

    def test_root_listing_mismatch_rejected(self):
        c,b,t,r,o=self.fixture()
        r["example/skills"]["tree"]=r["example/skills"]["tree"][:1]
        with self.assertRaisesRegex(ValueError,"root listing"): g.audit(c,b,t,r,o)

    def test_root_digest_divergence_blocks_promotion(self):
        c,b,t,r,o=self.fixture(); repo="example/skills"
        for collection in (t,r): collection[repo]["sha"]="a"*40
        c["skills"][0]["tree"]="a"*40
        b[0]["licenses"][0]["tree"]="a"*40
        j=g.audit(c,b,t,r,o)
        self.assertFalse(j["tree_checks"][repo]["root_digest_matches"])
        self.assertIn("root-tree-digest-unverified",j["records"][0]["reasons"])
        self.assertFalse(j["activation"])

    def test_control_byte_tamper_rejected(self):
        c,b,t,r,o=self.fixture()
        o[1]["content"]='{}'
        with self.assertRaisesRegex(ValueError,"blob mismatch"): g.audit(c,b,t,r,o)

    def test_missing_control_never_approved(self):
        c,b,t,r,o=self.fixture()
        j=g.audit(c,b,t,r,o[:1])
        self.assertIn("control-content-unverified",j["records"][0]["reasons"])
        self.assertFalse(j["dependency_closure_verified"])

    def test_duplicate_control_rejected(self):
        c,b,t,r,o=self.fixture()
        with self.assertRaises(ValueError): g.audit(c,b,t,r,o+o[:1])

    def test_public_snapshot(self):
        root=Path(__file__).resolve().parents[1]
        j=json.loads((root/"references/gitmk-companions-2026-12-27.json").read_text(encoding="utf-8"))
        cat=json.loads((root/"references/gitmk-skills.json").read_text(encoding="utf-8"))
        self.assertEqual(j["skills"],len(cat["skills"]))
        self.assertEqual(j["with_companions"],312)
        self.assertEqual(j["unique_companion_paths"],3035)
        self.assertEqual(j["control_status_counts"],{"size-limit":2,"verified-text":43})
        self.assertEqual({(r["repo"],r["path"],r["blob"]) for r in j["records"]},
                         {(r["repo"],r["path"],r["blob"]) for r in cat["skills"]})
        for row in j["records"]:
            self.assertFalse(row["activation"])
            self.assertFalse(row["dependency_closure_verified"])
            self.assertFalse(row["file_rights_verified"])
            self.assertIn("root-tree-digest-unverified",row["reasons"])
