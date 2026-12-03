import json
import tempfile
import unittest
from pathlib import Path
from scripts.design_import import import_storyboard, svg_state, figma_state, SVG_NS
from scripts.design_to_motion import compile_storyboard, sample_frame


def svg(x, key="hero", fill="#AA0000"):
    return (f'<svg xmlns="{SVG_NS}" width="300" height="200" viewBox="0 0 300 200">'
            f'<g id="group"><rect id="{key}" x="{x}" width="50" height="50" '
            f'fill="{fill}" data-token="brand"/></g></svg>').encode()


def figma(frame_id, node_id, x):
    bbox = dict(x=100, y=200, width=300, height=200)
    node = dict(id=node_id, type="RECTANGLE", absoluteBoundingBox=dict(
        x=100+x, y=200, width=50, height=50),
        relativeTransform=[[1,0,x],[0,1,0]],
        fills=[dict(type="SOLID", color=dict(r=1,g=0,b=0,a=1))],
        styles={"fill":"brand:1"})
    return {"nodes":{frame_id:{"document":dict(id=frame_id, type="FRAME",
            absoluteBoundingBox=bbox, relativeTransform=[[1,0,100],[0,1,200]], children=[node])}}}


class DesignImportTests(unittest.TestCase):
    def test_svg_roundtrip_and_provenance(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            (path/"a.svg").write_bytes(svg(0))
            (path/"b.svg").write_bytes(svg(100,"other"))
            manifest = dict(version=1,fps=30,states=[
                dict(frame=0,kind="svg",file="a.svg"),
                dict(frame=30,kind="svg",file="b.svg",mapping={"other":"hero"})])
            result = import_storyboard(manifest,path)
            project = compile_storyboard(result["storyboard"])
            self.assertEqual(sample_frame(project,15)[0]["x"],50)
            self.assertEqual(len(project["tokens"]),1)
            self.assertEqual(len(result["provenance"][0]["sha256"]),64)
            self.assertNotEqual(result["provenance"][0]["sha256"],result["provenance"][1]["sha256"])
            manifest["states"][1]["file"]="../b.svg"
            with self.assertRaises(ValueError):
                import_storyboard(manifest,path)

    def test_svg_rejections(self):
        good = svg(0)
        for bad in (good.replace(b"<rect ",b'<rect onclick="alert(1)" '),
                    good.replace(b"<g ",b'<g transform="translate(1)" '),
                    good.replace(b"<rect ",b'<path '),
                    good.replace(b"#AA0000",b"url(external)"),
                    b'<!DOCTYPE svg [<!ENTITY x "bad">]>'+good,
                    good.replace(b'width="50"',b'width="500"')):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                svg_state(bad,{}, {})
        tokens = {}
        svg_state(good,{},tokens)
        with self.assertRaises(ValueError):
            svg_state(svg(10,fill="#000000"),{},tokens)

    def test_figma_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)
            for f,n,x in (("1:1","2:1",0),("1:2","2:2",100)):
                (path/(f[-1]+".json")).write_text(json.dumps(figma(f,n,x)))
            result=import_storyboard(dict(version=1,fps=30,states=[
                dict(frame=0,kind="figma",file="1.json",node="1:1",mapping={"2:1":"hero"}),
                dict(frame=30,kind="figma",file="2.json",node="1:2",mapping={"2:2":"hero"})]),path)
            project=compile_storyboard(result["storyboard"])
            self.assertEqual(sample_frame(project,15)[0]["x"],50)
            self.assertEqual(len(project["tokens"]),1)

    def test_figma_rejects_rotation_and_gradient(self):
        for key,value in (("relativeTransform",[[0,1,0],[1,0,0]]),
                          ("fills",[{"type":"GRADIENT_LINEAR"}]),("cornerRadius",10)):
            data=figma("1:1","2:1",0)
            data["nodes"]["1:1"]["document"]["children"][0][key]=value
            with self.subTest(key=key), self.assertRaises(ValueError):
                figma_state(data,"1:1",{},{})

    def test_figma_requires_geometry_and_preserves_distinct_tokens(self):
        data=figma("1:1","2:1",0)
        node=data["nodes"]["1:1"]["document"]["children"][0]
        del node["relativeTransform"]
        with self.assertRaises(KeyError):
            figma_state(data,"1:1",{}, {})
        tokens={}
        svg_state(svg(0),{},tokens)
        svg_state(svg(0).replace(b'data-token="brand"',b'data-token="accent"'),{},tokens)
        self.assertEqual(len(tokens),2)
