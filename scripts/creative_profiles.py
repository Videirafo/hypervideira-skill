"""Original, fixed creative profiles; deterministic local composition and handoff."""
import argparse
import hashlib
import html
import json
import subprocess
from pathlib import Path

PROFILES = {
    "editorial": {"title":"IDEIA EM MOVIMENTO","subtitle":"Forma, ritmo e contraste","ground":"#F2E9D8","ink":"#17283B","accent":"#DD533C","secondary":"#E8B44A","layout":"editorial","rhythm":"modular cuts"},
    "glass-hud": {"title":"INTELIGÊNCIA VISUAL","subtitle":"Camadas, dados e profundidade","ground":"#101B30","ink":"#DDF7F6","accent":"#51D3C5","secondary":"#6381ED","layout":"hud","rhythm":"smooth tracking"},
    "theatrical": {"title":"O IMPACTO DA CENA","subtitle":"Tipografia, escala e gesto","ground":"#311E30","ink":"#FAEBD3","accent":"#E2A257","secondary":"#A86485","layout":"theatrical","rhythm":"dramatic beats"},
}
def plan(seconds):
    if type(seconds) is not int or seconds not in (15,30):
        raise ValueError("Only 15 or 30 second synthetic qualification")
    span=seconds//3
    scenes=[{"profile":name,"start":i*span,"end":(i+1)*span,**spec}
            for i,(name,spec) in enumerate(PROFILES.items())]
    data={"schema":"videira.creative-profiles/1","duration":seconds,"fps":30,"width":960,"height":540,
          "scenes":scenes,"synthetic":True,"publication_authorized":False}
    data["sha256"]=hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()).hexdigest()
    return data

def composition(seconds):
    p=plan(seconds)
    sections=[]
    for i,s in enumerate(p["scenes"]):
        n=s["profile"]; span=s["end"]-s["start"]
        style=";".join("--"+k+":"+s[k] for k in ("ground","ink","accent","secondary"))
        sections.append(f'<section id="s{i}" class="clip {n}" data-start="{s["start"]}" data-duration="{span}" data-track-index="0" style="{style}"><div class="shape"></div><div class="orbit"></div><div class="line"></div><div class="copy"><div class="label">VIDEIRA / 0{i+1}</div><h1>{html.escape(s["title"])}</h1><p>{html.escape(s["subtitle"])}</p></div><div class="counter">0{i+1} — 03</div></section>')
    return """<!doctype html><html lang="pt-BR"><head><meta charset="UTF-8"><script src="gsap.min.js"></script><style>
*{box-sizing:border-box}html,body{margin:0;width:960px;height:540px;overflow:hidden;font-family:Arial,sans-serif;background:#111}
#root,section{width:960px;height:540px;position:absolute;inset:0;overflow:hidden}
section{background:var(--ground);color:var(--ink)}
.copy{position:absolute;left:82px;top:144px;width:690px;z-index:2}.label{font-size:16px;letter-spacing:5px;font-weight:700}h1{font-size:70px;line-height:1.02;margin:22px 0;font-weight:800;max-width:680px}p{font-size:24px;margin:0}
.shape{position:absolute;width:275px;height:275px;right:25px;top:58px;background:var(--accent);border-radius:20px;transform:rotate(-18deg)}.orbit{position:absolute;right:80px;bottom:60px;width:190px;height:190px;border:18px solid var(--secondary);border-radius:50%%}.line{position:absolute;left:82px;bottom:68px;width:540px;height:5px;background:var(--accent);transform-origin:left center}.counter{position:absolute;right:46px;bottom:24px;font-size:15px;letter-spacing:2px}
.glass-hud .shape{background:transparent;border:2px solid var(--accent);box-shadow:0 0 28px var(--accent);border-radius:32px;transform:rotate(0)}.glass-hud .orbit{border-width:3px;box-shadow:0 0 26px var(--secondary)}.glass-hud .copy{border:1px solid var(--accent);padding:24px;background:rgba(20,40,65,.65);border-radius:18px;left:60px;top:120px}.glass-hud h1{font-size:58px}
.theatrical .shape{width:440px;height:440px;border-radius:50%%;right:-95px;top:-95px;opacity:.55}.theatrical .copy{top:155px}.theatrical h1{font-family:Georgia,serif;font-size:70px;font-style:italic}.theatrical .orbit{border-width:35px;right:-35px;bottom:-30px}
</style></head><body><div id="root" data-composition-id="main" data-start="0" data-duration="%d" data-width="960" data-height="540">%s</div><script>
const tl=gsap.timeline({paused:true}); const span=%d;
for(let i=0;i<3;i++){const s='#s'+i, t=i*span;tl.fromTo(s+' .copy',{opacity:0,y:35},{opacity:1,y:0,duration:.7,ease:'power2.out'},t);tl.fromTo(s+' .shape',{scale:.76,rotation:-15},{scale:1.1,rotation:12,duration:span,ease:'none'},t);tl.fromTo(s+' .orbit',{x:40,rotation:0},{x:-12,rotation:120,duration:span,ease:'none'},t);tl.fromTo(s+' .line',{scaleX:0},{scaleX:1,duration:span,ease:'none'},t);}
window.__timelines=window.__timelines||{};window.__timelines.main=tl;tl.seek(0);
</script></body></html>"""%(seconds,"".join(sections),seconds//3)

def native_project(seconds, engine):
    p=plan(seconds)
    if engine not in ("vmotion","motion-pro"):
        raise ValueError("Unsupported native engine")
    # These are explicit native approximations, not the HyperFrames renderer.
    styles={"editorial":"editorial","glass-hud":"network","theatrical":"kinetic"}
    scenes=[{"title":s["title"],"caption":s["subtitle"],"narration":s["subtitle"],
             "labels":[s["layout"],s["rhythm"]],"style":styles[s["profile"]],
             "seconds":s["end"]-s["start"],"transition":"cut"} for s in p["scenes"]]
    return {"schema_version":"motion-pro/1","title":"Videira | Perfis criativos",
            "width":360,"avatar":"none","captions":True,"voice":False,"music":False,
            "speed":155,"web":{"format":"16:9" if engine=="vmotion" else "9:16"},
            "scenes":scenes,"creative_profile_sha256":p["sha256"],
            "creative_profile_ids":[s["profile"] for s in p["scenes"]],
            "native_visual_equivalence":False,"publication_authorized":False}

def verify_media(seconds, directory):
    p=plan(seconds)
    directory=Path(directory).resolve(strict=True)
    from .validate import ROOT
    if directory==ROOT or ROOT in directory.parents or not directory.is_dir():
        raise ValueError("Use separate private media directory")
    media=directory/("%ds.mp4"%seconds)
    if media.is_symlink() or not media.is_file() or media.stat().st_size>100*1024*1024:
        raise ValueError("Invalid local qualification media")
    html_path=directory/("render%d"%seconds)/"index.html"
    if html_path.is_symlink() or not html_path.is_file() or html_path.read_text(encoding="utf-8")!=composition(seconds):
        raise ValueError("Composition mismatch")
    with media.open("rb") as stream: before=hashlib.file_digest(stream,"sha256").hexdigest()
    raw=subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-count_frames",
            "-show_entries","stream=codec_name,width,height,r_frame_rate,nb_read_frames,duration",
            "-of","json",str(media)],timeout=35)
    v=json.loads(raw)["streams"][0]
    with media.open("rb") as stream: after=hashlib.file_digest(stream,"sha256").hexdigest()
    passed=(before==after and v["codec_name"]=="h264" and v["width"]==p["width"] and
            v["height"]==p["height"] and v["r_frame_rate"]=="30/1" and
            int(v["nb_read_frames"])==seconds*30 and abs(float(v["duration"])-seconds)<0.04)
    return {"passed":passed,"media_sha256":after,"plan_sha256":p["sha256"],
            "frames":int(v["nb_read_frames"]),"duration":float(v["duration"]),
            "width":v["width"],"height":v["height"],"fps":30,
            "synthetic":True,"visual_review":"pending","renderer_identity_attested":False,
            "publication_authorized":False}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds",type=int,choices=(15,30),required=True)
    parser.add_argument("--html",type=Path)
    parser.add_argument("--native",choices=("vmotion","motion-pro"))
    parser.add_argument("--verify-media",type=Path)
    a=parser.parse_args(argv)
    if a.html:
        with a.html.open("x",encoding="utf-8") as out:out.write(composition(a.seconds))
    result=verify_media(a.seconds,a.verify_media) if a.verify_media else native_project(a.seconds,a.native) if a.native else plan(a.seconds)
    print(json.dumps(result,ensure_ascii=True,indent=2))
    return 0
