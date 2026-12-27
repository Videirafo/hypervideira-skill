import copy
import unittest
from scripts import gitmk_catalog as catalog
from scripts import reference_sync as sync

class GitMKTests(unittest.TestCase):
    def setUp(self):
        self.data=catalog.load()

    def test_real_snapshot(self):
        s=catalog.summary(self.data)
        self.assertEqual(s["sources"],30)
        self.assertEqual(s["files"],365)
        self.assertEqual(s["distinct_names"],364)
        self.assertEqual(s["existing_name_rows"],1)
        self.assertEqual(s["name_collision_rows"],2)
        self.assertEqual(s["new_sources"],16)
        self.assertFalse(s["activation"])

    def test_search_bounds(self):
        r=catalog.search(self.data,"MengTo",3)
        self.assertEqual(r["total_matches"],310)
        self.assertEqual(len(r["results"]),3)
        self.assertFalse(r["tier1_verified"])
        with self.assertRaises(ValueError):catalog.search(self.data,"",101)

    def test_reject_invalid_metadata(self):
        for patch in ({"blob":"bad"},{"path":"../bad/SKILL.md"},{"repo":"unknown/repo"},{"name_collision":True}):
            data=copy.deepcopy(self.data)
            data["skills"][0].update(patch)
            with self.assertRaises(ValueError):catalog.validate(data)
        data=copy.deepcopy(self.data)
        data["skills"].append(data["skills"][0])
        with self.assertRaises(ValueError):catalog.validate(data)

    def test_manual_source_retained(self):
        original={"id":1,"repo":"example/manual","url":"example/manual","description":None,"license":"MIT","language":None,"archived":False,"sources":["GitMK"],"categories":["review"],"reuse_status":"candidate-review"}
        other={**original,"id":2,"repo":"example/star","sources":["example"]}
        self.assertEqual({r["id"] for r in sync.merge([original],[other])},{1,2})
        merged=sync.merge([original],[{**original,"sources":["example"]}])
        self.assertEqual(merged[0]["sources"],["GitMK","example"])
