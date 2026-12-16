import unittest,sys,subprocess,json,math
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'tools'))
import hypercheck as h
class Tests(unittest.TestCase):
 def test_ratio(self): self.assertEqual(h.ratio(20000,[2000]*10)['ratio'],10)
 def test_ratio_median(self): self.assertEqual(h.ratio(5,[1,2,100])['median'],2)
 def test_ratio_small(self): self.assertTrue(h.ratio(1,[1])['exploratory'])
 def test_ratio_invalid(self):
  for baseline in ([],[0],[float('nan')],[-1],[True],['2']):
   with self.subTest(baseline=baseline),self.assertRaises(ValueError):h.ratio(2,baseline)
 def test_ratio_bad_target(self):
  with self.assertRaises(ValueError):h.ratio(-1,[2])
 def test_retention(self): self.assertEqual(h.retention(60,50,80,55)['drop_pp'],25)
 def test_retention_replay(self): self.assertEqual(h.retention(60,50,120,100)['seconds'],30)
 def test_retention_rise(self): self.assertEqual(h.retention(60,50,50,60)['drop_pp'],-10)
 def test_retention_invalid(self):
  for args in ((0,50,1,2),(1,101,1,2),(1,10,-1,2),(1,10,math.inf,2)):
   with self.subTest(args=args),self.assertRaises(ValueError):h.retention(*args)
 def test_chapters(self):self.assertTrue(h.chapters(60,[0,20,50])['valid'])
 def test_chapters_invalid(self):
  for starts in ([0,20,51],[1,20,50],[0,20],[0,40,20],[0,20,20],[0,20,70],[]):
   with self.subTest(starts=starts):self.assertFalse(h.chapters(60,starts)['valid'])
 def test_chapters_fraction(self):
  with self.assertRaises(ValueError):h.chapters(60,[0,20.1,50])
 def test_intervals_overlap(self):self.assertEqual(h.intervals([{'id':'a','start':1,'end':3},{'id':'b','start':2,'end':4}])['conflicts'],[['a','b']])
 def test_intervals_adjacent(self):self.assertTrue(h.intervals([{'id':'a','start':1,'end':3},{'id':'b','start':3,'end':4}])['valid'])
 def test_intervals_resource(self):self.assertTrue(h.intervals([{'id':'a','start':1,'end':3,'resource':'A'},{'id':'b','start':1,'end':3,'resource':'B'}])['valid'])
 def test_intervals_duplicate(self):
  with self.assertRaises(ValueError):h.intervals([{'id':'a','start':1,'end':3}]*2)
 def test_intervals_reverse(self):
  with self.assertRaises(ValueError):h.intervals([{'id':'a','start':3,'end':1}])
 def test_intervals_nested(self):self.assertEqual(len(h.intervals([{'id':'a','start':0,'end':8},{'id':'b','start':1,'end':6},{'id':'c','start':2,'end':3}])['conflicts']),3)
 def test_frames(self):self.assertEqual(h.frames(30,12)['frames'],360)
 def test_frames_fraction(self):self.assertEqual(h.frames(24,.1)['frames'],3)
 def test_frames_zero(self):
  with self.assertRaises(ValueError):h.frames(0,1)
 def test_budget(self):self.assertFalse(h.budget(4,[2,1,3])['fits'])
 def test_budget_reserve(self):self.assertEqual(h.budget(8,[2,3],1)['remaining'],2)
 def test_budget_boundary(self):self.assertTrue(h.budget(.3,[.1,.2])['fits'])
 def test_budget_bad_reserve(self):
  with self.assertRaises(ValueError):h.budget(2,[1],3)
 def test_hook(self):self.assertEqual(h.hook([2,2,2,2,2])['score'],10)
 def test_hook_invalid(self):
  for scores in ([2]*4,[3]*5,[True]*5,[1.5]*5):
   with self.subTest(scores=scores),self.assertRaises(ValueError):h.hook(scores)
 def test_cli(self):
  r=subprocess.run([sys.executable,str(root/'tools/hypercheck.py'),'ratio','{"target":20,"baseline":[2,2]}'],capture_output=True,text=True);self.assertEqual(r.returncode,0);self.assertEqual(json.loads(r.stdout)['ratio'],10)
 def test_cli_invalid(self):
  r=subprocess.run([sys.executable,str(root/'tools/hypercheck.py'),'ratio','bad'],capture_output=True,text=True);self.assertEqual(r.returncode,2);self.assertIn('error',json.loads(r.stderr))
 def test_cli_stdin(self):
  r=subprocess.run([sys.executable,str(root/'tools/hypercheck.py'),'frames','-'],input='{"fps":30,"seconds":12}',capture_output=True,text=True);self.assertEqual(json.loads(r.stdout)['frames'],360)
if __name__=='__main__': unittest.main(verbosity=2)
