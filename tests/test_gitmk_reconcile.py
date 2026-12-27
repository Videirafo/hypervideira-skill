import copy
import unittest
from scripts import gitmk_catalog
from scripts import gitmk_reconcile as r

class ReconcileTests(unittest.TestCase):
    def test_actual_snapshot(self):
        report = r.load()
        self.assertEqual(report["reviewed"],365)
        self.assertEqual(report["root_license_text_matched"],6)
        self.assertEqual(report["basic_frontmatter"],365)
        self.assertEqual(report["name_matches_path"],365)
        self.assertEqual(report["same_gitmk_content_rows"],0)
        self.assertFalse(report["activation"])
        self.assertFalse(report["semantic_equivalence_verified"])

    def fixture(self):
        catalog = gitmk_catalog.load()
        row = dict(catalog["skills"][0], id="mobile-game-camera")
        catalog["skills"] = [row]
        record = {"repo":row["repo"],"path":row["path"],"blob":row["blob"],"sha256":"a"*64,
                  "integrity_verified":True,"frontmatter_basic":True,"name_matches_path":True,"signals":[]}
        batch = {"catalog_source":catalog["source"],"catalog_snapshot":catalog["snapshot_date"],
                 "total_catalog":1,"reviewed":1,"records":[record],"licenses":[]}
        agentos = {"skills":[{"id":"mobile-game-camera","sha256":"a"*64},{"id":"mobile-game-controls","sha256":"b"*64},
                              {"id":"mobile-game-camera-controls","sha256":"c"*64}]}
        return catalog,batch,agentos

    def test_name_content_and_lexical_are_separate(self):
        catalog,batch,agentos = self.fixture()
        result = r.reconcile(catalog,[batch],agentos,{"mobile-game-camera"})
        self.assertEqual(result["external_exact_name_rows"],1)
        self.assertEqual(result["agentos_same_content_rows"],1)
        self.assertEqual(result["lexical_candidate_pairs"],1)
        self.assertEqual(result["records"][0]["exact_name_sources"],["agentos","native"])
        self.assertFalse(result["semantic_equivalence_verified"])

    def test_reject_missing_duplicate_or_wrong_blob(self):
        catalog,batch,agentos = self.fixture()
        for batches in ([],[batch,batch]):
            with self.assertRaises(ValueError):
                r.reconcile(catalog,batches,agentos,set())
        bad = copy.deepcopy(batch)
        bad["records"][0]["blob"] = "0"*40
        with self.assertRaises(ValueError):
            r.reconcile(catalog,[bad],agentos,set())

    def test_reject_unverified_observation(self):
        catalog,batch,agentos = self.fixture()
        batch["records"][0]["integrity_verified"] = False
        with self.assertRaises(ValueError):
            r.reconcile(catalog,[batch],agentos,set())
