import unittest
from scripts import learning_expansion as m, route, catalog

class TestLearningExpansion(unittest.TestCase):
    def test_paper(self):
        p=m.paper({"layers":["sky","hill","house"]})
        self.assertEqual(p["hold_start"],111)
        self.assertEqual(p["layers"][-1]["settled"],111)
        with self.assertRaises(ValueError): m.paper({"layers":["sky","sky"]})
    def test_hook(self):
        h=m.hook(dict(total=600,freeze=144,bridge_end=270,payoff_frames=30,cta_frames=75))
        self.assertEqual(h[2]["start"],270)
        self.assertEqual(h[-1]["end"],600)
        with self.assertRaises(ValueError): m.hook(dict(total=300,freeze=144,bridge_end=270,payoff_frames=30,cta_frames=75))
    def test_ugc(self):
        d=dict(product="demo",character="actor",outfit="casual",location="studio",action="show",dialogue="Veja este produto.",language="pt-BR",seconds=8,rights_reviewed=True,claims_reviewed=True)
        self.assertEqual(m.ugc(d)["product_lock"],"demo")
        with self.assertRaises(ValueError): m.ugc({**d,"claims_reviewed":False})
        with self.assertRaises(ValueError): m.ugc({**d,"dialogue":"x "*40})
    def test_cartoon(self):
        d=dict(speakers=["a","b"],frames=100,audio_rights_reviewed=True,lines=[dict(speaker="a",start=0,end=20,text="Oi")])
        self.assertEqual(m.cartoon(d)["tracks"]["b"],[])
        with self.assertRaises(ValueError): m.cartoon({**d,"lines":d["lines"]*2})
    def test_security(self):
        self.assertEqual(len(m.security({"project":"demo"})),5)
        self.assertTrue(all("NOT VERIFIED" in v for v in m.security({"project":"demo"}).values()))
    def test_calendar(self):
        d={"start":"2026-01-05","topics":[str(i) for i in range(20)]}
        c=m.calendar(d)
        self.assertEqual(len(c),20)
        self.assertEqual(sum(x["format"]=="carousel" for x in c),12)
        self.assertEqual(c[-1]["day"],"2026-01-30")
    def test_metrics(self):
        rows=[dict(job_id="a",reach=0,saves=0,shares=0),dict(job_id="b",reach=100,saves=5,shares=5)]
        self.assertEqual(m.OPERATIONS["metrics"]({"metrics":rows})[0]["save_share_per_reach"],.1)
    def test_handoff(self):
        d=m.handoff(dict(project="demo",engine="svg",payload={"test":1}))
        self.assertEqual(d["dispatch"],"not_authorized")
        self.assertEqual(d["payload_sha256"],m.digest(d["payload"]))
    def test_route_catalog(self):
        self.assertIn("learning-expansion",route.route("paper cut"))
        self.assertIn("learning-expansion",route.route("UGC"))
        self.assertTrue(any(x["id"]=="learning-expansion" for x in catalog.build()))
