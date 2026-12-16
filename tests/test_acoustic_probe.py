import unittest
from scripts.acoustic_probe import distance, greedy_decode
class AcousticProbeTests(unittest.TestCase):
    def test_distance(self):
        self.assertEqual(distance([1,2,3],[1,3]),1)
        self.assertEqual(distance([1,2],[1,2]),0)
        self.assertEqual(distance([], [1,2]),2)

    def test_ctc_collapse(self):
        self.assertEqual(greedy_decode([0,1,1,0,1,2,2,0]),[1,1,2])
