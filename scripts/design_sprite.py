"""V10: local character sprites, with a restricted vector subset and content digest."""
import hashlib
import io
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from .design_to_motion import require, integer, COLOR

MAX_BYTES=4*1024*1024
MAX_PIXELS=2048*2048
NS="http://www.w3.org/2000/svg"


def validate_sprite(spec,w,h):
    if spec is None:return None
    require(isinstance(spec,dict) and set(spec)=={"sha256","x","y","width","height"},"invalid sprite fields")
    require(isinstance(spec["sha256"],str) and re.fullmatch(r"[0-9a-f]{64}",spec["sha256"]),"invalid sprite digest")
    x=integer(spec["x"],0,w-1);y=integer(spec["y"],0,h-1)
    integer(spec["width"],1,w-x);integer(spec["height"],1,h-y)
    return dict(spec)


def decode_sprite(raw,kind):
    from PIL import Image, ImageDraw
    require(isinstance(raw,bytes) and 0<len(raw)<=MAX_BYTES,"sprite size limit")
    if kind==".png":
        with Image.open(io.BytesIO(raw),formats=["PNG"]) as im:
            require(im.format=="PNG" and im.width<=2048 and im.height<=2048
                    and im.width*im.height<=MAX_PIXELS and getattr(im,"n_frames",1)==1,"invalid PNG dimensions")
            im.verify()
        with Image.open(io.BytesIO(raw),formats=["PNG"]) as im:return im.convert("RGBA")
    require(kind==".svg","only PNG or restricted SVG")
    text=raw.decode("utf-8")
    require("<!" not in text and "<?" not in text,"XML directives forbidden")
    root=ET.fromstring(text);prefix="{"+NS+"}" if root.tag=="{"+NS+"}svg" else ""
    require(root.tag==prefix+"svg" and set(root.attrib)<={"width","height","viewBox"},"unsupported SVG root")
    def dim(key):
        v=root.attrib[key];require(re.fullmatch(r"[0-9]{1,4}",v),"integer canvas required")
        return integer(int(v),1,2048)
    w,h=dim("width"),dim("height")
    if "viewBox" in root.attrib:require(root.attrib["viewBox"].split()==["0","0",str(w),str(h)],"unsupported viewBox")
    image=Image.new("RGBA",(w,h));d=ImageDraw.Draw(image);count=0
    def n(v):
        require(isinstance(v,str) and re.fullmatch(r"[0-9]{1,5}(?:\.[0-9]{1,4})?",v),"invalid SVG coordinate")
        return float(v)
    def visit(node,depth):
        nonlocal count
        count+=1
        require(count<=500 and depth<=12 and not (node.text or "").strip() and not (node.tail or "").strip(),"SVG structure limit")
        a=node.attrib
        if node.tag==prefix+"g":
            require(set(a)<={"id"},"unsupported group attributes")
            for child in node:visit(child,depth+1)
            return
        require(len(node)==0,"nested shape")
        kind=node.tag.removeprefix(prefix) if prefix else node.tag
        fields={"rect":{"x","y","width","height"},"ellipse":{"cx","cy","rx","ry"},"polygon":{"points"}}
        require(kind in fields and set(a)<=fields[kind]|{"fill","id"},"unsupported SVG shape")
        fill=a.get("fill","#000000");require(COLOR.fullmatch(fill),"solid hexadecimal fill required")
        if kind=="rect":
            x,y,ww,hh=(n(a[k]) for k in ("x","y","width","height"))
            require(ww>0 and hh>0 and x+ww<=w and y+hh<=h,"shape outside canvas")
            d.rectangle((x,y,x+ww,y+hh),fill=fill)
        elif kind=="ellipse":
            x,y,rx,ry=(n(a[k]) for k in ("cx","cy","rx","ry"))
            require(rx>0 and ry>0 and x-rx>=0 and y-ry>=0 and x+rx<=w and y+ry<=h,"shape outside canvas")
            d.ellipse((x-rx,y-ry,x+rx,y+ry),fill=fill)
        else:
            pairs=a["points"].split();require(3<=len(pairs)<=200,"invalid polygon")
            pts=[tuple(n(k) for k in pair.split(",")) for pair in pairs]
            require(all(len(p)==2 and p[0]<=w and p[1]<=h for p in pts),"invalid polygon point")
            d.polygon(pts,fill=fill)
    require(not (root.text or "").strip(),"unexpected SVG text")
    for child in root:visit(child,0)
    require(count>0,"empty SVG")
    return image


def load_sprite(path,expected=None):
    path=Path(path)
    require(path.is_file() and not path.is_symlink(),"local sprite required")
    with path.open("rb") as f:raw=f.read(MAX_BYTES+1)
    digest=hashlib.sha256(raw).hexdigest()
    require(expected is None or digest==expected,"sprite digest mismatch")
    from PIL import Image
    try:return decode_sprite(raw,path.suffix.lower()),digest
    except (ET.ParseError,UnicodeError,OSError,Image.DecompressionBombError,KeyError,TypeError,OverflowError) as exc:
        raise ValueError("invalid sprite data") from exc


def prepare_sprite(path,spec,w,h):
    spec=validate_sprite(spec,w,h)
    require((path is None)==(spec is None),"sprite file and metadata must be supplied together")
    if spec is None:return None
    from PIL import Image
    im,_=load_sprite(path,spec["sha256"])
    im.thumbnail((spec["width"],spec["height"]),Image.Resampling.LANCZOS)
    return im,spec


def composite_sprite(image,prepared):
    if prepared is None:return image
    sprite,spec=prepared
    x=spec["x"]+(spec["width"]-sprite.width)//2;y=spec["y"]+spec["height"]-sprite.height
    image.alpha_composite(sprite,(x,y))
    return image
