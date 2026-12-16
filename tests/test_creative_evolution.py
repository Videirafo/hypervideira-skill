import importlib.util
import json
import struct
import tempfile
import unittest
from pathlib import Path
from scripts import agent_runtime as r, creative_qualification as q, kinetic_captions as k, depth_geometry as g

class ContractTests(unittest.TestCase):
    def test_camera(self):
        self.assertEqual(g.camera_path()["keys"][-1]["frame"],59)
        with self.assertRaises(ValueError):g.camera_path(True)
    def test_caption_escape(self):
        self.assertEqual(k.escape("{x}\\N"),"xN")
    def test_ass(self):
        self.assertIn("Dialogue:",k.subtitles([{"text":"Olá","start":0,"end":.5,"probability":.9}],1))
    def test_worker_eligibility(self):
        w={"id":"worker","online":True,"probe_verified":True,"render_authorized":True,"available_ram_gib":8,"swap_used_ratio":.2,"disk_gib":20,"capabilities":["remotion","webgl2"]}
        self.assertEqual(q.choose_worker("native-3d",[w])["worker"],"worker")
        w["swap_used_ratio"]=.85
        self.assertEqual(q.choose_worker("native-3d",[w])["decision"],"BLOCKED")
    def test_unverified_worker(self):
        w={"id":"worker","online":True,"probe_verified":True,"render_authorized":False,"available_ram_gib":8,"swap_used_ratio":.2,"disk_gib":20,"capabilities":["ffmpeg","libass"]}
        self.assertIsNone(q.choose_worker("kinetic-captions",[w])["worker"])
    def test_runtime_argument(self):
        with tempfile.TemporaryDirectory() as t:
            db=Path(t)/"q.sqlite3";r.init(db)
            with self.assertRaises(ValueError):r.enqueue(db,"demo","a"*40,"depth-mesh","file")
    def test_missing_receipts(self):
        with tempfile.TemporaryDirectory() as t:self.assertFalse(q.review(t)["passed"])

@unittest.skipUnless(importlib.util.find_spec("numpy"),"Optional numerical engine")
class GeometryTests(unittest.TestCase):
    def test_glb(self):
        import numpy as np
        d=g.mesh(np.zeros((16,16),dtype=np.float32),4);blob=g.glb(d)
        self.assertEqual(struct.unpack("<4sII",blob[:12]),(b"glTF",2,len(blob)))
        self.assertTrue(d["triangles"])
    def test_bad_depth(self):
        import numpy as np
        with self.assertRaises(ValueError):g.mesh(np.ones((16,16))*2)
    def test_shift(self):
        import numpy as np
        from scripts.temporal_vision import shift
        self.assertEqual(shift(np.ones((4,4)),1,0).sum(),12)
    def test_background_unknown(self):
        import numpy as np
        from scripts.temporal_vision import reconstruct
        f=np.ones((4,4,3))*120;m=np.ones((4,4))
        out,stats=reconstruct([f],[m])
        self.assertEqual(stats["unknown_pixels"],16)
        self.assertEqual(out[:,:,3].sum(),0)
    def test_stabilize(self):
        import numpy as np
        from scripts.temporal_vision import stabilize
        a=np.full((4,4),.8);b=np.full((4,4),.6)
        self.assertTrue(np.allclose(stabilize(a,b,0,0),.75))
