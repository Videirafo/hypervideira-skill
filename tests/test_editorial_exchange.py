import tempfile
import unittest
from pathlib import Path
from scripts.editorial_review import revision
from scripts.editorial_exchange import packet, import_metrics, FIELDS

class ExchangeTests(unittest.TestCase):
    def fixture(self,lines):
        return (",".join(FIELDS)+"\n"+"\n".join(lines)+"\n").encode()
    def row(self,post="p1",reach="100",saves="5",shares="3",account="demo"):
        return ",".join(["instagram",account,post,"a"*64,"2026-01-01","2026-01-07",reach,saves,shares])
    def load(self,rows):
        return import_metrics(self.fixture(rows),"instagram","demo","2026-01-01","2026-01-07","synthetic")
    def test_metrics(self):
        r=self.load([self.row(),self.row(),self.row("p2",reach="0"),self.row("p3",saves="")])
        self.assertEqual(len(r["metrics"]),3)
        self.assertEqual(r["metrics"][0]["save_share_per_reach"],0.08)
        self.assertIsNone(r["metrics"][1]["save_share_per_reach"])
        self.assertIsNone(r["metrics"][2]["save_share_per_reach"])
        self.assertEqual(r["provenance"],"synthetic")
    def test_scope_and_conflicts(self):
        for rows in ([self.row(account="other")],[self.row(),self.row(saves="6")],[self.row(reach="-1")],[]):
            with self.assertRaises(ValueError):self.load(rows)
    def test_packet(self):
        c={"format":"vertical-video","brief":"Synthetic"}
        job={"content":c,"job_id":revision(c),"dispatch":"not_authorized","cost_ceiling":0}
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"demo.mp4";f.write_bytes(b"synthetic")
            r=packet(job,f);rev=r.pop("revision")
            self.assertEqual(rev,revision(r))
            self.assertEqual(r["publication"],"not_authorized")
            job["job_id"]="stale"
            with self.assertRaises(ValueError):packet(job,f)
