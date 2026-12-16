import unittest
from scripts.acoustic_probe import distance
class AcousticProbeTests(unittest.TestCase):
    def test_distance(self):
        self.assertEqual(distance([1,2,3],[1,3]),1)
        self.assertEqual(distance([1,2],[1,2]),0)
        self.assertEqual(distance([], [1,2]),2)
