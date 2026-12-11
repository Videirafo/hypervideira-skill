import hashlib
import sqlite3
import tempfile
import unittest
from pathlib import Path
from scripts.editorial_review import revision
from scripts.editorial_bridge import timeline, profiles, save_brand, read_brands, dashboard

class BridgeTests(unittest.TestCase):
    def job(self):
        c={"format":"vertical-video","width":1080,"height":1920}
        return {"content":c,"job_id":revision(c),"dispatch":"not_authorized","cost_ceiling":0}
    def asset(self,p,frames):
        p.write_bytes(b"synthetic")
        return {"path":p.name,"frames":frames,"sha256":hashlib.sha256(b"synthetic").hexdigest()}
    def test_timeline(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d);v=self.asset(r/"a.mp4",240);a=self.asset(r/"b.wav",120)
            t=timeline(self.job(),r,v,a)
            self.assertEqual(t["timeline"]["dialogue"][0]["end"],120)
            self.assertEqual(t["timeline"]["videoCuts"][0]["end"],240)
            self.assertEqual(t["publication"],"not_authorized")
    def test_tamper_and_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d);v=self.asset(r/"a.mp4",240)
            v["sha256"]="b"*64
            with self.assertRaises(ValueError): timeline(self.job(),r,v)
            v["path"]="../a.mp4"
            with self.assertRaises(ValueError): timeline(self.job(),r,v)
    def test_voice_budget(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d);v=self.asset(r/"a.mp4",120);a=self.asset(r/"b.wav",240)
            with self.assertRaises(ValueError): timeline(self.job(),r,v,a)
    def test_brand_version_and_escape(self):
        b={"name":"<script>","audience":"Demo","voice":"Clear","typography":"Sans",
           "palette":["#FFFFFF","#000000"],"reference_hashes":["a"*64]}
        db=profiles(sqlite3.connect(":memory:"))
        a=save_brand(db,"demo",b)
        self.assertEqual(a,save_brand(db,"demo",b))
        b["voice"]="Friendly"
        self.assertNotEqual(a,save_brand(db,"demo",b))
        rows=read_brands(db)
        self.assertEqual(len(rows),2)
        self.assertNotIn("<script>",dashboard([],rows))
        db.close()