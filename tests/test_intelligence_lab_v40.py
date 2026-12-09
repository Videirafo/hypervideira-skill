import unittest
from scripts.intelligence_lab_v40 import plan
class V40(unittest.TestCase):
    def test_native_hd(self):
        p=plan()
        self.assertEqual((p["width"],p["height"],p["fps"],p["frames"]),(1080,1920,30,90))
        self.assertEqual(p["scenes"][0]["end"],90)
        self.assertFalse(p["publication_authorized"])
    def test_identity(self):
        from scripts.intelligence_lab_v32 import build_plan
        self.assertEqual(plan()["identity_sha256"],build_plan()["identity_sha256"])
        self.assertIsNone(plan()["reference"])
if __name__=="__main__":unittest.main()
