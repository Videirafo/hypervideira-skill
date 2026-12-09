import unittest
from scripts.creative_tiny_v70 import PRESETS,verify
from scripts.creative_worker_v70 import validate
from pathlib import Path
import tempfile
class Tests(unittest.TestCase):
    def test_prosody(self):
        self.assertGreater(PRESETS["energetic"][0],PRESETS["calm"][0])
        self.assertGreater(PRESETS["energetic"][2],PRESETS["calm"][2])
    def test_reject_unverified_model(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):verify(d)
    def test_worker_contract(self):
        with self.assertRaises(ValueError):validate({},Path("."))
if __name__=="__main__":unittest.main()
