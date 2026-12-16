import importlib.util
import unittest
from scripts import neural_vision as n, word_captions as w

class WordTests(unittest.TestCase):
    def test_words(self):
        out=w.validated([{"text":"Olá","start":.1,"end":.3,"probability":.9},{"text":"mundo","start":.4,"end":.9,"probability":.8}],1)
        self.assertTrue(w.compare_script(out,"Olá, mundo!")["text_matches"])
    def test_mismatch(self):
        r=w.compare_script([{"text":"mundo"}],"Olá mundo")
        self.assertEqual(r["word_error_rate"],.5)
        self.assertFalse(r["automatic_release"])
    def test_overlap(self):
        with self.assertRaises(ValueError):
            w.validated([{"text":"a","start":.1,"end":.4,"probability":.9},{"text":"b","start":.3,"end":.5,"probability":.9}],1)
    def test_nonfinite(self):
        with self.assertRaises(ValueError): w.validated([{"text":"a","start":float("nan"),"end":.5,"probability":.9}],1)
    def test_bad_probability(self):
        with self.assertRaises(ValueError): w.validated([{"text":"a","start":.1,"end":.5,"probability":2}],1)
    def test_model_hashes(self):
        self.assertTrue(all(len(v[1])==64 for v in n.PINNED_MODELS.values()))

@unittest.skipUnless(importlib.util.find_spec("numpy") and importlib.util.find_spec("PIL"),"Optional local media dependencies")
class CameraTests(unittest.TestCase):
    def test_normalize_constant(self):
        import numpy as np
        with self.assertRaises(ValueError):n.normalize(np.ones((2,2)))
    def test_mask_quality(self):
        from PIL import Image
        ref=Image.new("L",(4,4),255)
        self.assertTrue(n.mask_quality(Image.new("F",(4,4),1),ref)["quality_pass"])
        self.assertFalse(n.mask_quality(Image.new("F",(4,4),0),ref)["quality_pass"])
    def test_camera_mismatch(self):
        from PIL import Image
        im=Image.new("RGB",(8,8))
        with self.assertRaises(ValueError):n.camera_frame(im,Image.new("F",(4,4)),Image.new("F",(8,8)),0)
    def test_camera_valid(self):
        from PIL import Image
        im=Image.new("RGB",(12,12),"red");alpha=Image.new("F",im.size,.5);depth=Image.new("F",im.size,.5)
        self.assertEqual(n.camera_frame(im,alpha,depth,.5,Image.new("RGB",im.size,"white")).size,im.size)
    def test_invalid_roi(self):
        from PIL import Image
        with self.assertRaises(ValueError):n.subject_alpha(Image.new("RGB",(8,8)),None,[0,0,20,20])
