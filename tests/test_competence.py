import unittest
from scripts.competence import check, SAAS_GATES, MATERIALS

D = "a"*64

class CompetenceTests(unittest.TestCase):
    def test_saas(self):
        d = dict(schema=1, evidence={g:D for g in SAAS_GATES}, revision=D, real_charges=False)
        self.assertEqual(check("saas",d), [])
        del d["evidence"]["restore"]
        self.assertTrue(check("saas",d))
    def test_character(self):
        d = dict(schema=1, reference=D, invariants=["shape","palette","clothing"], views={v:D for v in ("front","side","back")}, shots=[{"id":"s1","reference":D}])
        self.assertFalse(check("character",d))
        d["shots"][0]["reference"]="b"*64
        self.assertTrue(check("character",d))
    def test_materials(self):
        for material,moves in MATERIALS.items():
            d=dict(schema=1,material=material,motion=list(moves),start=D,end=D)
            self.assertFalse(check("material",d))
            d["motion"]=["unrelated"]
            self.assertTrue(check("material",d))
    def test_technical(self):
        d=dict(schema=1,mode="synthetic",label="Illustration",clinical_use=False,frames=24,stages=[dict(name="start",start=0,end=12),dict(name="end",start=12,end=24)])
        self.assertFalse(check("technical",d))
        d["stages"][1]["start"]=13
        self.assertTrue(check("technical",d))
    def test_camera(self):
        d=dict(schema=1,transport="offline",remote_execution=False,poses=[dict(ms=0,position=[0,0,0],quaternion=[1,0,0,0]),dict(ms=20,position=[1,0,0],quaternion=[1,0,0,0])])
        self.assertFalse(check("camera",d))
        d["poses"][1]["ms"]=0
        self.assertTrue(check("camera",d))
    def test_campaign(self):
        d=dict(schema=1,hooks=["One","Two","Three"],body="Body",cta="See more",hypothesis="Test",metric="Retention",rights_reviewed=True,claims_reviewed=True,publish=False)
        self.assertFalse(check("campaign",d))
        d["publish"]=True
        self.assertTrue(check("campaign",d))
    def test_voice(self):
        d=dict(schema=1,mode="simulation",network=False,real_call=False,recording=False,spending=False,events=["start","consent","dialog","end"])
        self.assertFalse(check("voice",d))
        d["real_call"]=True
        self.assertTrue(check("voice",d))
    def test_knowledge(self):
        d=dict(schema=1,competency="analysis",purpose="review",limitation="synthetic",source=D,reviewed=True,private_data=False)
        self.assertFalse(check("knowledge",d))
        d["private_data"]=True
        self.assertTrue(check("knowledge",d))
    def test_bad_inputs(self):
        for k in ("saas","character","material","technical","camera","campaign","voice","knowledge"):
            self.assertTrue(check(k,{}))
            self.assertTrue(check(k,[]))
