import base64
import unittest
from scripts.portable_rig import build_rig

class PortableRigTests(unittest.TestCase):
    def test_structure_and_animation(self):
        g=build_rig();self.assertEqual(g,build_rig())
        data=base64.b64decode(g["buffers"][0]["uri"].split(",",1)[1])
        self.assertEqual(len(data),g["buffers"][0]["byteLength"])
        for v in g["bufferViews"]:
            self.assertEqual(v["byteOffset"]%4,0)
            self.assertLessEqual(v["byteOffset"]+v["byteLength"],len(data))
        for n in g["nodes"]:
            for child in n.get("children",[]):self.assertLess(child,len(g["nodes"]))
        for a in g["animations"]:
            for c in a["channels"]:
                self.assertLess(c["sampler"],len(a["samplers"]))
                self.assertLess(c["target"]["node"],len(g["nodes"]))
        self.assertEqual({a["name"] for a in g["animations"]},{"walk","wave","expression"})
        self.assertTrue(all("pbrMetallicRoughness" in m for m in g["materials"]))
