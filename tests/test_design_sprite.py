import hashlib
import io
import tempfile
import unittest
from pathlib import Path
from importlib.util import find_spec
from scripts.design_sprite import validate_sprite,decode_sprite,load_sprite,prepare_sprite
from scripts.design_av import compile_av,overlay_frame
from scripts.design_director import direct_script

SVG=b'<svg width="100" height="100"><g id="head"><ellipse cx="50" cy="30" rx="20" ry="20" fill="#CCAA88"/></g><rect x="25" y="50" width="50" height="40" fill="#335577"/></svg>'


class SpriteTests(unittest.TestCase):
    def spec(self):
        return dict(sha256=hashlib.sha256(SVG).hexdigest(),x=20,y=30,width=100,height=100)

    def test_bounds(self):
        s=self.spec();self.assertEqual(validate_sprite(s,360,640),s)
        for patch in ({"x":300},{"width":0},{"sha256":"bad"},{"path":"outside"}):
            with self.assertRaises(ValueError):validate_sprite({**s,**patch},360,640)
        p=direct_script(["Praia e litoral"]);p["sprite"]=s;compile_av(p)

    @unittest.skipUnless(find_spec("PIL"),"Pillow optional")
    def test_svg_and_png(self):
        im=decode_sprite(SVG,".svg")
        self.assertEqual(im.getpixel((0,0))[3],0)
        self.assertEqual(im.getpixel((50,30)),(204,170,136,255))
        b=io.BytesIO();im.save(b,format="PNG")
        self.assertEqual(decode_sprite(b.getvalue(),".png").tobytes(),im.tobytes())
        for payload in (b'<svg width="1" height="1"><script>bad</script></svg>',
                        b'<!DOCTYPE svg><svg width="1" height="1"/>',
                        b'<svg width="9999" height="1"/>',
                        b'<svg width="10" height="10"><image href="data:abc"/></svg>',
                        b'<svg width="10" height="10"><rect x="0" y="0" width="1" height="1" fill="url(x)"/></svg>'):
            with self.assertRaises(ValueError):decode_sprite(payload,".svg")

    @unittest.skipUnless(find_spec("PIL"),"Pillow optional")
    def test_digest_and_composition(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"actor.svg";path.write_bytes(SVG)
            s=self.spec();prepared=prepare_sprite(path,s,360,640)
            p=direct_script(["Praia e litoral"]);p["sprite"]=s
            compiled,_=compile_av(p)
            a=overlay_frame(compiled,0,[],p["worlds"],p["shots"])
            b=overlay_frame(compiled,0,[],p["worlds"],p["shots"],sprite=prepared)
            self.assertEqual(b.getpixel((70,60)),(204,170,136))
            self.assertEqual(a.getpixel((20,30)),b.getpixel((20,30)))
            self.assertTrue(a.tobytes()!=b.tobytes())
            with self.assertRaises(ValueError):load_sprite(path,"0"*64)
            with self.assertRaises(ValueError):prepare_sprite(None,s,360,640)
