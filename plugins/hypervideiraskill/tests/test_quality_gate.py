import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
from quality_gate import evaluate

class QualityTests(unittest.TestCase):
    def run_gate(self, **changes):
        d = dict(complexity=3, coverage_pct=100, similarity=.2, killed=8, survived=2, sha='abc')
        d.update(changes)
        return evaluate(d, 'abc')
    def test_pass(self): self.assertEqual(self.run_gate()['status'], 'PASS')
    def test_formula(self): self.assertEqual(self.run_gate(coverage_pct=0)['crap'],12)
    def test_crap_boundary(self): self.assertEqual(self.run_gate(complexity=10)['status'],'FAIL')
    def test_similarity_boundary(self): self.assertEqual(self.run_gate(similarity=.8)['status'],'FAIL')
    def test_mutation_boundary(self): self.assertEqual(self.run_gate(killed=8,survived=2)['status'],'PASS')
    def test_mutation_fail(self): self.assertEqual(self.run_gate(killed=7,survived=3)['status'],'FAIL')
    def test_empty_mutants(self): self.assertEqual(self.run_gate(killed=0,survived=0)['status'],'BLOCKED')
    def test_negative_mutants(self): self.assertEqual(self.run_gate(killed=-1)['status'],'BLOCKED')
    def test_missing(self): self.assertEqual(evaluate({'sha':'abc'},'abc')['status'],'BLOCKED')
    def test_sha_mismatch(self): self.assertEqual(self.run_gate(sha='def')['status'],'BLOCKED')
    def test_no_sha(self): self.assertEqual(evaluate({},None)['status'],'BLOCKED')
    def test_nan(self): self.assertEqual(self.run_gate(coverage_pct=float('nan'))['status'],'BLOCKED')
    def test_range(self): self.assertEqual(self.run_gate(coverage_pct=101)['status'],'BLOCKED')
    def test_bool(self): self.assertEqual(self.run_gate(complexity=True)['status'],'BLOCKED')
    def test_string(self): self.assertEqual(self.run_gate(similarity='0.1')['status'],'BLOCKED')
    def test_zero_complexity(self): self.assertEqual(self.run_gate(complexity=0)['status'],'BLOCKED')
    def test_multiple_failures(self): self.assertEqual(len(self.run_gate(complexity=11,similarity=.9,killed=0)['reasons']),3)
    def test_non_object(self): self.assertEqual(evaluate([], 'abc')['status'],'BLOCKED')

if __name__=='__main__': unittest.main(verbosity=2)
