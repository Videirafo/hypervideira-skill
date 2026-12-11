import tempfile
import unittest
from scripts.editorial_queue import connect, enqueue, transition
from scripts.editorial_review import revision
from scripts.editorial_batch import run_batch

class BatchTests(unittest.TestCase):
    def fixture(self):
        db=connect(":memory:")
        keys=[]
        for i in range(3):
            c={"brief":str(i)}
            k=revision(c)
            enqueue(db,{"content":c,"job_id":k,"cost_ceiling":0,"dispatch":"not_authorized"})
            keys.append(k)
        self.addCleanup(db.close)
        return db,keys
    def test_batch_and_skip(self):
        db,keys=self.fixture()
        calls=[]
        def runner(db,key,*args):
            calls.append(key)
            transition(db,key,"draft","rendering")
            transition(db,key,"rendering","review")
            return {"job_id":key}
        with tempfile.TemporaryDirectory() as d:
            a=run_batch(db,keys,d,"ff","font",runner=runner)
            b=run_batch(db,keys,d,"ff","font",runner=runner)
        self.assertEqual(calls,keys)
        self.assertEqual(a["processed"],3)
        self.assertEqual([x["status"] for x in b["results"]],["skipped"]*3)
    def test_stop_on_failure(self):
        db,keys=self.fixture()
        def fail(*args): raise RuntimeError("synthetic")
        with tempfile.TemporaryDirectory() as d:
            a=run_batch(db,keys,d,"ff","font",runner=fail)
        self.assertEqual(a["processed"],1)
        self.assertEqual(a["results"][0]["status"],"error")
    def test_invalid_batch(self):
        db,keys=self.fixture()
        with tempfile.TemporaryDirectory() as d:
            for items in ([],keys+keys,["missing"]):
                with self.assertRaises(ValueError):
                    run_batch(db,items,d,"ff","font")