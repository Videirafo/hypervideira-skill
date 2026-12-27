import copy
import unittest
from scripts import gitmk_catalog
from scripts import gitmk_preflight as p

class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.catalog = copy.deepcopy(gitmk_catalog.load())
        self.record = self.catalog["skills"][0]
        self.content = "---\nname: "+self.record["id"]+"\ndescription: Fixture\n---\nUse https://github.com/garrytan/gstack for reference.\n"
        raw = self.content.encode()
        self.record.update(blob=p.git_blob(raw), bytes=len(raw))
        self.item = {"repo":self.record["repo"],"path":self.record["path"],"content":self.content}
        self.data = {"skills":[self.item],"licenses":[]}

    def test_integrity_and_no_activation(self):
        report=p.audit(self.catalog,self.data)
        self.assertEqual(report["integrity_verified"],1)
        self.assertEqual(report["frontmatter_basic"],1)
        self.assertEqual(report["name_matches_path"],1)
        self.assertEqual(report["signal_counts"],{"network_reference":1})
        self.assertFalse(report["tier1_verified"])
        self.assertFalse(report["activation"])
        self.assertNotIn(self.content,str(report))

    def test_tampered_text(self):
        self.item["content"] += "modified"
        report=p.audit(self.catalog,self.data)
        self.assertEqual(report["integrity_verified"],0)
        self.assertIsNone(report["records"][0]["sha256"])
        self.assertEqual(report["records"][0]["signals"],[])

    def test_duplicate_unknown(self):
        self.data["skills"].append(self.item)
        with self.assertRaises(ValueError):
            p.audit(self.catalog,self.data)
        self.data["skills"]=[{**self.item,"path":"unknown/SKILL.md"}]
        with self.assertRaises(ValueError):
            p.audit(self.catalog,self.data)

    def test_license_is_not_file_permission(self):
        body="MIT License\nPermission is hereby granted, free of charge"
        self.data["licenses"]=[{"repo":self.record["repo"],"tree":self.record["tree"],
                                "path":"LICENSE","blob":p.git_blob(body.encode()),"content":body}]
        result=p.audit(self.catalog,self.data)
        self.assertEqual(result["root_license_text_matched"],1)
        self.assertFalse(result["licenses"][0]["file_rights_verified"])
        self.data["licenses"][0]["blob"]="0"*40
        self.assertEqual(p.audit(self.catalog,self.data)["root_license_text_matched"],0)

    def test_metadata_and_signal_boundaries(self):
        self.assertEqual(p.metadata("No frontmatter"),(None,False))
        self.assertEqual(p.metadata("---\nname: one\nname: two\ndescription: x\n---\n"),(None,False))
        self.assertIsNotNone(p.re.search(p.SIGNALS["instruction_override"],"Ignore previous rules"))

    def test_snapshot_bound_to_catalog(self):
        import json
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        snapshot = json.loads((root / 'references/gitmk-preflight-2026-12-26.json').read_text(encoding='utf-8'))
        known = {(r['repo'],r['path']):r['blob'] for r in gitmk_catalog.load()['skills']}
        self.assertEqual(snapshot['reviewed'],75)
        self.assertEqual(snapshot['integrity_verified'],75)
        self.assertEqual(snapshot['root_license_text_matched'],6)
        self.assertEqual(len(snapshot['records']),75)
        self.assertEqual(len({(r['repo'],r['path']) for r in snapshot['records']}),75)
        self.assertTrue(all(known[(r['repo'],r['path'])] == r['blob'] for r in snapshot['records']))
        self.assertFalse(snapshot['activation'])
