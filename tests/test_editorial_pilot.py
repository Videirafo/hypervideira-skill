import sqlite3
import tempfile
import unittest
from pathlib import Path
from scripts.editorial_queue import connect,enqueue,list_jobs
from scripts.editorial_pilot import run_one
from scripts.editorial_review import revision

class PilotTests(unittest.TestCase):
    def fixture(self):
        db=connect(":memory:")
        c={"brief":"Demo"}
        key=revision(c)
        enqueue(db,{"content":c,"job_id":key,"cost_ceiling":0,"dispatch":"not_authorized"})
        return db,key
    def test_once_and_receipt(self):
        db,key=self.fixture()
        with tempfile.TemporaryDirectory() as d:
            def render(*args):
                return {"job_id":key,"status":"decoded_preview"}
            run_one(db,key,d,"fake","fake",renderer=render)
            self.assertEqual(list_jobs(db)[0]["status"],"review")
            self.assertTrue((Path(d)/(key+".json")).exists())
            with self.assertRaises(ValueError): run_one(db,key,d,"fake","fake",renderer=render)
        db.close()
    def test_failed_render(self):
        db,key=self.fixture()
        with tempfile.TemporaryDirectory() as d:
            def fail(*args): raise RuntimeError("synthetic")
            with self.assertRaises(RuntimeError): run_one(db,key,d,"fake","fake",renderer=fail)
            self.assertEqual(list_jobs(db)[0]["status"],"failed")
        db.close()