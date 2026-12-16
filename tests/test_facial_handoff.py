import unittest
from scripts.facial_handoff import compile_track
from scripts import agent_runtime
def states():
    return [{"frame":i,"viseme":"rest" if i<15 else "open","energy":.2} for i in range(30)]
class FacialTests(unittest.TestCase):
    def test_compact(self):
        t=compile_track(states(),"a"*64,1)
        self.assertEqual(t["visemes"],[{"start":0,"end":15,"value":"X"},{"start":15,"end":30,"value":"D"}])
        self.assertFalse(t["neural_lipsync"])
    def test_hash(self):
        with self.assertRaises(ValueError):compile_track(states(),"bad",1)
    def test_missing_frame(self):
        with self.assertRaises(ValueError):compile_track(states()[:-1],"a"*64,1)
    def test_bad_shape(self):
        s=states();s[0]["viseme"]="invalid"
        with self.assertRaises(ValueError):compile_track(s,"a"*64,1)
    def test_bad_energy(self):
        s=states();s[0]["energy"]=float("nan")
        with self.assertRaises(ValueError):compile_track(s,"a"*64,1)
    def test_explicit_root(self):
        with self.assertRaises(ValueError):agent_runtime.dispatch("facial-handoff","synthetic")
