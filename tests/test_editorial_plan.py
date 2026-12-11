import unittest
from scripts.editorial_plan import brand_errors, plan, performance, rank_topics

class EditorialPlanTests(unittest.TestCase):
    def brand(self):
        return {"name":"Demo", "audience":"Synthetic audience", "voice":"Clear",
                "typography":"Sans serif", "palette":["#101010","#FFFFFF"],
                "reference_hashes":["a"*64]}
    def topics(self):
        return [{"topic": "Example "+str(i), "source":"https://github.com/anthropics/skills",
                 "observed_on":"2026-01-01", "rights":"reviewed", "relevance":i,
                 "evidence":3,"originality":4} for i in range(4)]
    def test_brand(self):
        self.assertFalse(brand_errors(self.brand()))
        self.assertTrue(brand_errors({"palette": []}))
    def test_formats_and_no_dispatch(self):
        formats=["carousel","animated-carousel","vertical-video","long-video"]
        out=plan(self.brand(),self.topics(),"2026-01-01",formats)
        self.assertEqual(len(out["jobs"]),4)
        self.assertEqual(out["jobs"][2]["content"]["height"],1920)
        self.assertEqual(out["jobs"][3]["renderer_hint"],"Motion Pro")
        self.assertTrue(all(j["dispatch"]=="not_authorized" for j in out["jobs"]))
        self.assertFalse(out["network_used"])
    def test_rank_distinct(self):
        topics=self.topics()
        self.assertEqual(rank_topics(topics+topics)[0]["topic"],"Example 3")
        self.assertEqual(len(rank_topics(topics+topics)),4)
    def test_rights_required(self):
        t=self.topics()
        t[0]["rights"]="unknown"
        with self.assertRaises(ValueError): rank_topics(t)
    def test_invalid_score(self):
        t=self.topics()
        t[0]["evidence"]=float("nan")
        with self.assertRaises(ValueError): rank_topics(t)
    def test_invalid_source(self):
        t=self.topics()
        t[0]["source"]="file:///test"
        with self.assertRaises(ValueError): rank_topics(t)
    def test_no_repeated_topics(self):
        with self.assertRaises(ValueError):
            plan(self.brand(),self.topics()[:1],"2026-01-01",["carousel","long-video"])
    def test_metric_zero(self):
        out=performance([{"job_id":"a","reach":0,"saves":0,"shares":0},
                         {"job_id":"b","reach":100,"saves":3,"shares":2}])
        self.assertEqual(out[0]["save_share_per_reach"],0.05)
        self.assertIsNone(out[1]["save_share_per_reach"])
    def test_invalid_metric(self):
        with self.assertRaises(ValueError):
            performance([{"job_id":"a","reach":-1,"saves":0,"shares":0}])