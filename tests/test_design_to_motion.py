import copy
import unittest
from scripts.design_to_motion import compile_storyboard, sample_frame, motion_gate


def layer(key, x, token="brand"):
    return dict(id=key, x=x, y=0, width=100, height=100, opacity=1, token=token)


def source():
    return dict(version=1, fps=30, canvas=dict(width=1080, height=1920),
                tokens={"brand":"#AA0000", "accent":"#AA0000"},
                states=[dict(frame=0, layers=[layer("hero", 0),layer("exit", 0)]),
                        dict(frame=30, layers=[layer("hero", 200),layer("enter", 100)])])


class DesignMotionTests(unittest.TestCase):
    def test_interpolation(self):
        p = compile_storyboard(source())
        f = {l["id"]:l for l in sample_frame(p, 15)}
        self.assertEqual(f["hero"]["x"], 100)
        self.assertEqual(f["enter"]["opacity"], .5)
        self.assertEqual(f["exit"]["opacity"], .5)
        self.assertEqual(p["durationFrames"], 31)
        self.assertEqual(len(sample_frame(p, 30)), 2)

    def test_rotation_backward_compatible(self):
        s = source()
        s["states"][1]["layers"][0]["rotation"] = 90
        p = compile_storyboard(s)
        self.assertEqual(sample_frame(p, 0)[0]["rotation"], 0)
        self.assertEqual(sample_frame(p, 15)[0]["rotation"], 45)
        s["states"][1]["layers"][0]["rotation"] = float("inf")
        with self.assertRaises(ValueError):
            compile_storyboard(s)

    def test_token_identity_crossfade(self):
        s = source()
        s["states"][1]["layers"][0]["token"] = "accent"
        f = [l for l in sample_frame(compile_storyboard(s),15) if l["id"]=="hero"]
        self.assertEqual([l["opacity"] for l in f], [.5,.5])
        self.assertEqual([l["token"] for l in f], ["brand","accent"])

    def test_invalid(self):
        for key,value in (("x",float("nan")),("width",0),("opacity",2),
                          ("token","missing"),("id","../../etc")):
            s = source()
            s["states"][0]["layers"][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                compile_storyboard(s)
        s=source()
        s["states"][1]["frame"]=0
        with self.assertRaises(ValueError):
            compile_storyboard(s)
        s=source()
        s["states"][0]["layers"].append(copy.deepcopy(s["states"][0]["layers"][0]))
        with self.assertRaises(ValueError):
            compile_storyboard(s)

    def test_motion_gate(self):
        self.assertTrue(motion_gate([(b"\x00\xff", b"\x00\xff")])["pass"])
        self.assertFalse(motion_gate([(b"\x00", b"\xff")])["pass"])
        for windows in ([], [(b"", b"")], [(b"a", b"ab")]):
            with self.assertRaises(ValueError):
                motion_gate(windows)
        with self.assertRaises(ValueError):
            motion_gate([(b"a",b"a")],float("nan"))
