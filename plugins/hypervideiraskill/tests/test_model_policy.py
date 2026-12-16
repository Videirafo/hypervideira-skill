import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
from model_policy import eligible_routes

def route(**kw):
    return dict(dict(name='test', authorized=True, verified=True, healthy=True, local_inference=False, approved_private=False, approved_sensitive=False, cost=0, capabilities=['text']), **kw)

class Policy(unittest.TestCase):
    def test_public(self): self.assertEqual(eligible_routes([route()], 'public', 0), ['test'])
    def test_private(self): self.assertEqual(eligible_routes([route()], 'private', 0), [])
    def test_sensitive(self): self.assertEqual(eligible_routes([route()], 'sensitive', 0), [])
    def test_unknown(self): self.assertEqual(eligible_routes([route()], 'unknown', 0), [])
    def test_local(self): self.assertEqual(eligible_routes([route(local_inference=True)], 'private', 0), ['test'])
    def test_approved(self): self.assertEqual(eligible_routes([route(approved_private=True)], 'private', 0), ['test'])
    def test_private_not_sensitive(self): self.assertEqual(eligible_routes([route(approved_private=True)], 'sensitive', 0), [])
    def test_invalid_cost(self): self.assertEqual(eligible_routes([route(cost=x) for x in [None, True, 'NaN', -1, 'Infinity']], 'public', 0), [])
    def test_budget(self): self.assertEqual(eligible_routes([route(cost=1)], 'public', 0), [])
    def test_authorization(self): self.assertEqual(eligible_routes([route(authorized=False),route(verified=False),route(healthy=False)], 'public', 0), [])
    def test_capability(self): self.assertEqual(eligible_routes([route()], 'public', 0, ['vision']), [])
    def test_partial(self): self.assertEqual(eligible_routes([route()], 'public', 0, partial=True), [])
    def test_side_effect(self): self.assertEqual(eligible_routes([route()], 'public', 0, side_effect=True), [])
    def test_order(self): self.assertEqual(eligible_routes([route(name='B',cost=1),route(name='A'),route(name='A')], 'public', 1), ['A','B'])

if __name__ == '__main__': unittest.main()
