import json
import unittest
from urllib.parse import urlunsplit
from scripts.editorial_queue import connect, enqueue
from scripts.editorial_publication import observe,compare

class PublicationTests(unittest.TestCase):
    def fixture(self):
        return {"source":"Supermetrics Instagram Insights","provenance":"authenticated_connector",
          "account":"demo","retrieval_date":"2026-01-31","period_start":"2026-01-01","period_end":"2026-01-30",
          "cache_used":False,"metric_semantics":"media_snapshot_not_period_deltas",
          "rows":[{"media_id":"123","media_permalink":urlunsplit(("https", "www.instagram.com", "/reel/demo/", "", "")),
                   "timestamp":"2026-01-05 12:00:00","media_caption":"Test","media_product_type":"REELS",
                   "media_reach":100,"media_saved":2,"media_shares":3}]}
    def run_observe(self, d):
        return observe(json.dumps(d).encode())
    def test_stable_identity(self):
        d=self.fixture();a=self.run_observe(d);d["rows"][0]["media_reach"]=200;b=self.run_observe(d)
        self.assertEqual(a["jobs"][0]["job_id"],b["jobs"][0]["job_id"])
        self.assertIsNone(a["jobs"][0]["production_job_id"])
        self.assertEqual(a["jobs"][0]["metrics"]["save_share_per_reach"],0.05)
        self.assertEqual(a["publication"],"not_authorized")
    def test_duplicate_and_invalid(self):
        d=self.fixture();d["rows"].append({**d["rows"][0],"media_reach":200})
        with self.assertRaises(ValueError):self.run_observe(d)
        for key,value in [("media_permalink",urlunsplit(("https", "invalid.example", "/reel/demo/", "", ""))),("media_reach",True),("media_id","abc")]:
            d=self.fixture();d["rows"][0][key]=value
            with self.assertRaises(ValueError):self.run_observe(d)
    def test_compare_requires_labels(self):
        r=self.run_observe(self.fixture())
        with self.assertRaises(ValueError):compare(r,{})
        out=compare(r,{"123":"humor"})
        self.assertFalse(out["automatic_weight_updates"])
        self.assertFalse(out["causal_claims"])
    def test_unknown_metric(self):
        d=self.fixture();d["rows"][0]["media_saved"]=None
        self.assertIsNone(self.run_observe(d)["jobs"][0]["metrics"]["save_share_per_reach"])
    def test_historical_records_not_renderable(self):
        j=self.run_observe(self.fixture())["jobs"][0]
        db=connect(":memory:")
        try:
            with self.assertRaises(ValueError):enqueue(db,j)
        finally:db.close()
