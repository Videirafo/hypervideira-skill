import unittest
import xml.etree.ElementTree as ET
from scripts.design_to_motion import compile_storyboard
from scripts.design_render import preflight, svg_frame, raster_frame
from importlib.util import find_spec


def scene():
    def layer(x, rotation=0):
        return dict(id="card",x=x,y=10,width=30,height=20,opacity=1,rotation=rotation,token="blue")
    return dict(version=1,fps=30,canvas=dict(width=100,height=80),
                tokens={"blue":"#3355FF"},states=[
                    dict(frame=0,layers=[layer(0)]),
                    dict(frame=30,layers=[layer(60,90)])])


class RenderTests(unittest.TestCase):
    def test_svg_geometry(self):
        p=compile_storyboard(scene())
        svg=ET.fromstring(svg_frame(p,15))
        rect=list(svg)[0]
        self.assertEqual(rect.attrib["x"],"30.0")
        self.assertEqual(rect.attrib["fill"],"#3355FF")
        self.assertEqual(rect.attrib["transform"],"rotate(45.0 45.0 20.0)")

    def test_resource_caps(self):
        for canvas,end in ((dict(width=101,height=80),30),
                           (dict(width=1920,height=1080),1800),
                           (dict(width=100,height=80),1800)):
            s=scene()
            s["canvas"]=canvas
            s["states"][1]["frame"]=end
            with self.subTest(canvas=canvas,end=end),self.assertRaises(ValueError):
                preflight(compile_storyboard(s),True)

    def test_unresolved_media_rejected(self):
        s=scene()
        s["assets"]={"a":{"kind":"png","sha256":"a"*64}}
        s["states"][0]["layers"][0].pop("token")
        s["states"][0]["layers"][0]["asset"]="a"
        with self.assertRaises(ValueError):
            svg_frame(compile_storyboard(s),0)

    @unittest.skipUnless(find_spec("PIL"),"optional Pillow not installed")
    def test_raster_pixels(self):
        p=compile_storyboard(scene())
        image=raster_frame(p,0)
        self.assertEqual(image.size,(100,80))
        self.assertEqual(image.getpixel((15,15)),(51,85,255))
        self.assertEqual(image.getpixel((80,70)),(0,0,0))
        self.assertNotEqual(raster_frame(p,0).tobytes(),raster_frame(p,30).tobytes())
