import unittest
from scripts.creative_editing_v30 import LINES,VOICES,FPS,FRAMES,frame_image,foley_catalog,lut_cube
class Tests(unittest.TestCase):
    def test_dialogue(self):
        self.assertEqual([x[2] for x in LINES],[0,60,120,180,240,300])
        self.assertEqual(LINES[-1][3],FRAMES)
        self.assertEqual(set(x[0] for x in LINES),set(VOICES))
    def test_native(self):
        env={s:[0.0]*FRAMES for s in VOICES}
        im=frame_image(0,env)
        self.assertEqual(im.size,(1080,1920))
        env["ana"][0]=1
        self.assertNotEqual(im.tobytes(),frame_image(0,env).tobytes())
    def test_lut(self):
        lines=lut_cube().splitlines()
        self.assertEqual(len(lines),4+17**3)
        self.assertTrue(all(0<=float(v)<=1 for l in lines[4:] for v in l.split()))
    def test_foley(self):
        self.assertIn("whoosh",{f["id"] for f in foley_catalog()})
if __name__=="__main__":unittest.main()
