import unittest
from scripts.creative_neural_v50 import timeline,viseme
from scripts.creative_story_v50 import sample_visemes
class Tests(unittest.TestCase):
    def test_counts(self):
        a,n=timeline([{"phoneme":"a","samples":100},{"phoneme":"m","samples":20}],240)
        self.assertEqual(n,120);self.assertEqual(a[1]["start_sample"],100)
        self.assertEqual(a[1]["viseme"],"closed")
    def test_frame_sampling(self):
        r={"rate":120,"samples":20,"phonemes":[{"start_sample":0,"end_sample":10,"viseme":"A"},{"start_sample":10,"end_sample":20,"viseme":"O"}]}
        self.assertEqual(sample_visemes(r,range(3)),["A","O","closed"])
    def test_gap(self):
        r={"rate":120,"samples":20,"phonemes":[{"start_sample":0,"end_sample":9,"viseme":"A"},{"start_sample":10,"end_sample":20,"viseme":"O"}]}
        with self.assertRaises(ValueError):sample_visemes(r,range(3))
    def test_viseme(self):
        self.assertEqual(viseme("u"),"O");self.assertEqual(viseme("p"),"closed")
if __name__=="__main__":unittest.main()
