import copy
import hashlib
import unittest
from importlib.util import find_spec
from scripts.design_director import (CAMERAS, direct_script, validate_shots, camera_values,
    camera_drawing, shot_drawing, directed_background)
from scripts.design_world import build_world
from scripts.design_av import compile_av, overlay_frame


class DirectorTests(unittest.TestCase):
    def fixture(self):
        return direct_script(["Explorador na praia e no litoral", "Explorador na cachoeira aproxima detalhe",
                              "Estúdio TikTok câmera influencer à direita"])

    def test_plan_and_invalid_tracks(self):
        data=self.fixture();p,cues=compile_av(data)
        self.assertEqual(p["durationFrames"],144)
        self.assertEqual([s["camera"] for s in data["shots"]],["parallax","push","pan-right"])
        for patch in ({"camera":"unknown"},{"start":49},{"frames":1},{"identityLock":"yes"}):
            bad=copy.deepcopy(data);bad["shots"][1].update(patch)
            with self.subTest(patch=patch),self.assertRaises(ValueError):compile_av(bad)
        bad=copy.deepcopy(data);bad["shots"].pop()
        with self.assertRaises(ValueError):compile_av(bad)

    def test_camera_and_parallax(self):
        data=self.fixture();w=data["worlds"][0];d=build_world(w,360,640,0)
        for mode in CAMERAS:
            for t in (0,.5,1):
                self.assertGreaterEqual(camera_values(mode,t)[0],1)
                self.assertEqual(camera_drawing(d,mode,t).svg(),camera_drawing(d,mode,t).svg())
        a=camera_drawing(d,"parallax",0);b=camera_drawing(d,"parallax",1)
        shifts={}
        for x,y in zip(a.shapes,b.shapes):
            if x[0]=="rect":shifts[x[3]]=y[1][0]-x[1][0]
        self.assertGreater(shifts["torso"],shifts["sky"])

    def test_identity_palette(self):
        data=self.fixture();w=data["worlds"][0]
        groups={"torso","head","hair","eyes","mouth","leg-left","leg-right","feet"}
        def palette(s):
            d=build_world(s,360,640,0,identity_lock=True)
            return [(g,c) for k,xy,c,g in d.shapes if g in groups]
        self.assertEqual(palette(w),palette({**w,"skin":"neon"}))

    @unittest.skipUnless(find_spec("PIL"),"Pillow optional")
    def test_full_sequence_and_transition_endpoints(self):
        data=self.fixture();p,_=compile_av(data);worlds=data["worlds"];shots=data["shots"]
        w,h=360,640;fps=p["fps"]
        def frame(i):return overlay_frame(p,i,[],worlds,shots)
        self.assertEqual(frame(47).tobytes(),frame(48).tobytes())
        n=shots[1]["frames"];end=48+n-1
        self.assertEqual(frame(end).tobytes(),shot_drawing(worlds[1],shots[1],w,h,end,fps).image().tobytes())
        shots[1]["transition"]="dip-black"
        self.assertIsNone(frame(48+n//2).getbbox())
        digest=hashlib.sha256()
        for i in range(p["durationFrames"]):
            im=frame(i);self.assertEqual(im.size,(w,h));digest.update(im.tobytes())
        self.assertEqual(len(digest.hexdigest()),64)

    @unittest.skipUnless(find_spec("PIL"),"Pillow optional")
    def test_legacy_background(self):
        d=self.fixture();p,_=compile_av(d);w=d["worlds"][0]
        self.assertEqual(directed_background(d["worlds"],[],360,640,12,24).tobytes(),
                         build_world(w,360,640,.5).image().tobytes())
