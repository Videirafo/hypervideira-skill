import unittest
from scripts.creative_neural_v60 import MODELS, PRESETS, timeline
from scripts.creative_story_v60 import sample_visemes
from scripts.creative_av_editor_v60 import local_asset
from pathlib import Path
import tempfile
import hashlib
class Tests(unittest.TestCase):
    def test_models(self):
        self.assertEqual(set(MODELS),{"cadu","faber","jeff","edresson"})
        self.assertTrue(all(len(a)==len(b)==64 for a,b in MODELS.values()))
    def test_presets(self):
        self.assertGreater(PRESETS["calm"][0],PRESETS["energetic"][0])
    def test_visemes(self):
        t,n=timeline([{"phoneme":"a","samples":10},{"phoneme":"m","samples":10}],120)
        self.assertEqual(sample_visemes({"rate":120,"samples":n,"phonemes":t},range(3)),["A","closed","closed"])
    def test_asset_digest(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);f=p/"a.wav";f.write_bytes(b"fixture")
            reg={"a.wav":{"rights":"original","sha256":hashlib.sha256(b"fixture").hexdigest()}}
            self.assertEqual(local_asset(p,"a.wav",reg),f)
            f.write_bytes(b"changed")
            with self.assertRaises(ValueError):local_asset(p,"a.wav",reg)
    def test_path(self):
        with self.assertRaises(ValueError):local_asset(Path("."),"../private.wav",{})
if __name__=="__main__":unittest.main()
