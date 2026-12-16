import importlib.util
import tempfile
import unittest
from pathlib import Path
from scripts import agent_runtime as r, viseme_preview as v
class VisemeTests(unittest.TestCase):
    def test_shapes(self):
        self.assertEqual(v.phonetic_shapes("mɔf"),["closed","round","teeth"])
    def test_rest(self):
        frames=v.timeline([{"text":"oi","start":.1,"end":.5,"probability":.9}],1,lambda t:"oi",[.5]*30)
        self.assertEqual(frames[0]["viseme"],"rest")
        self.assertEqual(frames[-1]["viseme"],"rest")
        self.assertIn("round",{s["viseme"] for s in frames})
    def test_invalid_envelope(self):
        with self.assertRaises(ValueError):v.timeline([{"text":"oi","start":0,"end":.5,"probability":.9}],1,lambda t:"oi",[.5])
    def test_runtime_requires_operator(self):
        with self.assertRaises(ValueError):r.dispatch("video-tracking","synthetic")
    def test_runtime_rejects_paths(self):
        with tempfile.TemporaryDirectory() as t:
            db=Path(t)/"q.sqlite3";r.init(db)
            with self.assertRaises(ValueError):r.enqueue(db,"demo","a"*40,"viseme-preview","untrusted")
@unittest.skipUnless(importlib.util.find_spec("numpy"),"Optional numerical dependency")
class TrackingTests(unittest.TestCase):
    def test_translation(self):
        import numpy as np
        from scripts.temporal_vision import shift
        from scripts.video_tracking import track
        a=np.random.default_rng(42).integers(0,255,(80,80)).astype(float)
        t=track(a,shift(a,6,4),[20,20,50,50],8)
        self.assertEqual((t["dx"],t["dy"]),(6,4))
    def test_untextured(self):
        import numpy as np
        from scripts.video_tracking import track
        with self.assertRaises(ValueError):track(np.ones((64,64)),np.ones((64,64)),[16,16,40,40])
    def test_fill_preserves_observed(self):
        import numpy as np
        from scripts.video_tracking import fill_unknown
        a=np.full((12,12,4),100,dtype=np.uint8);a[:,:,3]=255;a[4:8,4:8]=0
        b,p=fill_unknown(a)
        self.assertTrue(np.array_equal(b[p==255],a[p==255]))
        self.assertEqual(int((p==128).sum()),16)
        self.assertTrue((b[:,:,3]==255).all())
    def test_fill_no_source(self):
        import numpy as np
        from scripts.video_tracking import fill_unknown
        with self.assertRaises(ValueError):fill_unknown(np.zeros((8,8,4),dtype=np.uint8))
