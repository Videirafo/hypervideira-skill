import unittest
from scripts.editorial_native import prepare, verify_report, check_checkout
from scripts.editorial_review import revision

class NativeTests(unittest.TestCase):
    def fixture(self):
        c={"format":"vertical-video","brief":"Synthetic editorial brief","width":1080,"height":1920}
        j={"job_id":revision(c),"content":c,"dispatch":"not_authorized","cost_ceiling":0}
        r={"schema":"videira.guided-plan/1","review_required":True,"rendered":False,
           "scenes":[{"title":"Demo","caption":"Demo caption","seconds":12}],
           "guidance":{"dispatch":False,"rendered":False}}
        return j,r
    def test_native_contract(self):
        _,r=self.fixture()
        self.assertEqual(verify_report(r,12),r)
        for key,value in (("rendered",True),("review_required",False),("scenes",[])):
            with self.assertRaises(ValueError):verify_report({**r,key:value},12)
        with self.assertRaises(ValueError):verify_report(r,8)
    def test_invalid_guidance(self):
        _,r=self.fixture()
        r["guidance"]["dispatch"]=True
        with self.assertRaises(ValueError):verify_report(r,12)
    def test_pin_and_revision(self):
        j,_=self.fixture()
        with self.assertRaises(ValueError):check_checkout(".", "main")
        j["job_id"]="stale"
        with self.assertRaises(ValueError):prepare(j,".","a"*40,".")
    def test_duration(self):
        j,_=self.fixture()
        with self.assertRaises(ValueError):prepare(j,".","a"*40,".",duration=30)
