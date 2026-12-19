import importlib.util
import unittest
from scripts.facial_controls import compile_controls
from scripts import agent_runtime as r
def fixture():
 return {"schema":"videira-estimated-visemes/1","neural_lipsync":False,"review_required":True,"publication_authorized":False,"fps":30,"frames":30,"audio_sha256":"a"*64,"visemes":[{"start":0,"end":15,"value":"D"},{"start":15,"end":30,"value":"A"}]}
class ControlTests(unittest.TestCase):
 def test_closure(self):
  result=compile_controls(fixture(),[{"start":0,"end":30,"mood":"happy"}])
  self.assertEqual(result["controls"][15]["jaw"],0)
  self.assertEqual(result["controls"][0]["jaw"],.25)
  self.assertFalse(result["neural_lipsync"])
 def test_bad_direction(self):
  with self.assertRaises(ValueError):compile_controls(fixture(),[{"start":1,"end":30,"mood":"happy"}])
 def test_bad_code(self):
  j=fixture();j["visemes"][0]["value"]="unknown"
  with self.assertRaises(ValueError):compile_controls(j,[{"start":0,"end":30,"mood":"neutral"}])
 def test_missing_root(self):
  with self.assertRaises(ValueError):r.dispatch("facial-controls","synthetic")
@unittest.skipUnless(importlib.util.find_spec("numpy"),"Optional numerical dependency")
class NumericalTests(unittest.TestCase):
 def test_ctc(self):
  from scripts.phoneme_ctc import align
  import numpy as np
  a=np.full((7,3),-10.)
  for f,t in enumerate([0,1,1,0,2,2,0]):a[f,t]=10
  j=align(a,[1,2],0)
  self.assertEqual([(x["start"],x["end"]) for x in j["phones"]],[(.02,.06),(.08,.12)])
  self.assertFalse(j["model_inference_verified"])
 def test_repeat(self):
  from scripts.phoneme_ctc import align
  with self.assertRaises(ValueError):align([[0,1],[0,1]],[1,1],0)
 def test_invalid_scores(self):
  from scripts.phoneme_ctc import align
  with self.assertRaises(ValueError):align([[float("nan"),0]],[1],0)
 @unittest.skipUnless(importlib.util.find_spec("PIL"),"Optional Pillow")
 def test_similarity(self):
  from scripts.similarity_tracking import fixture
  self.assertTrue(fixture()["passed"])
