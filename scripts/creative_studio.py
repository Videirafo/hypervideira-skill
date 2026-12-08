"""Local creative studio: validated scene timeline, audio mix, render, artifact audit."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import platform
import shutil
import tempfile
import importlib.util
import os

from .design_to_motion import require, integer
from .design_world import ENV,SKINS,CAST,OBJECTS,DEFAULT
from .design_av import compile_av,render_av
from .physics_engine import validate_physics,bake_track
from .sound_design import mix
from .media_quality import audit
from .neural_voice import synthesize

def file_sha(path):
    with Path(path).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def library():
    return {"environments":sorted(ENV),"skins":sorted(SKINS),"characters":sorted(CAST),
            "objects":sorted(OBJECTS),"source":"original procedural design_world presets"}

def readiness():
    return {"platform":platform.system(),"architecture":platform.machine(),
            "tools":{k:bool(shutil.which(k)) for k in ("ffmpeg","ffprobe","piper","blender","node")},
            "modules":{k:bool(importlib.util.find_spec(k)) for k in ("PIL","kokoro","onnxruntime")},
            "free_bytes":shutil.disk_usage(".").free,
            "remote_dispatch":False,"remotion_runtime_verified":False}

def timeline(project):
    p,cues=compile_av(project)
    tracks=[]
    for key in ("worlds","worldPro","shots","cameraPro","physics","performances","overlays"):
        for item in project.get(key,[]):
            tracks.append({"track":key,"start":item["start"],"end":item.get("end"),"data":item})
    return {"schema":1,"fps":p["fps"],"frames":p["durationFrames"],"canvas":p["canvas"],
            "tracks":tracks,"target":"neutral-timeline","runtime_verified":False}

def demo(full_hd=False):
    w,h=(1080,1920) if full_hd else (360,640)
    fps=20;frames=80
    worlds=[dict(start=0,end=40,**{**DEFAULT,"environment":"beach","character":"explorer","object":"book","motion":"wave"}),
            dict(start=40,end=80,**{**DEFAULT,"environment":"creator-studio","character":"host","object":"microphone","motion":"explain"})]
    shots=[dict(start=0,camera="parallax",transition="cut",frames=0,identityLock=True),
           dict(start=40,camera="push",transition="dissolve",frames=6,identityLock=True)]
    def camera(start,target):
        return dict(start=start,target=target,parallax=True,orbit=.025,keyframes=[
            dict(frame=0,x=0,y=0,zoom=1,easing="linear"),dict(frame=39,x=0,y=0,zoom=1.35,easing="smooth")])
    project=dict(storyboard=dict(version=1,fps=fps,canvas=dict(width=w,height=h),states=[
        dict(frame=0,layers=[]),dict(frame=frames-1,layers=[])]),worlds=worlds,shots=shots,
        worldPro=[dict(start=0,lighting="sunset",weather="dust",particles=12,seed=12,foreground=True,propMotion="float"),
                  dict(start=40,lighting="day",weather="clear",particles=0,seed=5,foreground=False,propMotion="pulse")],
        cameraPro=[camera(0,"character"),camera(40,"face")],
        performances=[dict(start=0,end=40,emotion="happy",pose="wave"),dict(start=40,end=80,emotion="focused",pose="explain")],
        physics=[dict(start=0,gravity=3,floor=.88,friction=.2,bodies=[
            dict(id="ball",x=.80,y=.58,vx=-.15,vy=.1,radius=.035,color="#F3C77C",bounce=.7)]),
            dict(start=40,gravity=0,floor=.9,friction=0,bodies=[])],
        overlays=[dict(start=0,end=40,text="CREATIVE STUDIO",x=int(w*.08),y=int(h*.10),size=int(w*.045),role="title",fade=4),
                  dict(start=40,end=80,text="MOVIMENTO E SOM",x=int(w*.08),y=int(h*.10),size=int(w*.045),role="title",fade=4)])
    return {"schema":1,"project":project,"sound":{"tracks":[],"events":[
        {"kind":"wind","frame":0,"gain":.28},{"kind":"whoosh","frame":35,"gain":.5},
        {"kind":"pulse","frame":55,"gain":.32}]},"require_voice":False}

def produce(plan,root,output):
    require(isinstance(plan,dict) and plan.get("schema")==1 and type(plan.get("require_voice")) is bool,
            "invalid studio plan")
    require(set(plan)<={"schema","project","sound","require_voice","approved_voice_sha256"},
            "unknown plan fields")
    project=plan["project"];p,cues=compile_av(project)
    require(not project.get('voiceMotion',False),'mixed audio must not drive mouth motion; separate clean narration required')
    sound=plan["sound"]
    require(isinstance(sound,dict) and set(sound)=={"tracks","events"},"invalid sound plan")
    root=Path(root).resolve(strict=True)
    out=Path(output).absolute()
    require(out.parent.is_dir() and not out.exists() and not out.is_symlink(),"new studio output directory required")
    tracks=sound["tracks"]
    require(isinstance(tracks,list) and all(isinstance(t,dict) for t in tracks),"invalid tracks")
    voices=[t for t in tracks if t.get("role")=="voice"]
    require(not plan["require_voice"] or len(voices)==1,"approved voice required")
    if voices:
        require(len(voices)==1,"one approved narration track per studio job")
        rel=Path(voices[0]["path"])
        require(not rel.is_absolute() and ".." not in rel.parts,"unsafe voice path")
        src=root/rel
        require(src.resolve().is_relative_to(root) and src.is_file() and not src.is_symlink()
                and file_sha(src)==plan.get("approved_voice_sha256"),"voice approval digest mismatch")
    fps=p["fps"];frames=p["durationFrames"];w,h=p["canvas"]["width"],p["canvas"]["height"]
    worlds=project.get("worlds",[])
    _,impacts=bake_track(validate_physics(project.get("physics",[]),worlds,w,h,fps),worlds,fps,frames)
    require(isinstance(sound["events"],list) and all(isinstance(e,dict) and "kind" in e and "frame" in e for e in sound["events"]),"invalid sound events")
    events=list(sound["events"])
    existing={(e["kind"],e["frame"]) for e in events}
    events.extend(e for e in impacts if (e["kind"],e["frame"]) not in existing)
    require(bool(tracks or events),"studio requires explicit soundtrack")
    with tempfile.TemporaryDirectory(dir=out.parent) as folder:
        stage=Path(folder)
        wav=stage/"sound.wav"
        mixed=mix(dict(fps=fps,frames=frames,tracks=tracks,events=events),root,wav)
        report=render_av(project,stage/"video.mp4",audio=wav)
        qa=audit(stage/"video.mp4",dict(width=w,height=h,fps=fps,frames=frames,audio=True,motion=True))
        require(qa["sha256"]==report["sha256"],"render digest mismatch")
        result={"schema":1,"render":report,"mix":mixed,"quality":qa,
                "voice_present":bool(voices),"neural_voice_verified":False,"publication_authorized":False}
        (stage/"report.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
        (stage/"timeline.json").write_text(json.dumps(timeline(project),indent=2),encoding="utf-8")
        (stage/"project.json").write_text(json.dumps(plan,indent=2),encoding="utf-8")
        # Output directory is created exclusively, never overwrite an existing job.
        out.mkdir()
        for name in ("sound.wav","video.mp4","report.json","timeline.json","project.json"):
            os.link(stage/name,out/name)
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="action",required=True)
    sub.add_parser("library");sub.add_parser("readiness")
    d=sub.add_parser("demo");d.add_argument("output",type=Path);d.add_argument("--full-hd",action="store_true")
    r=sub.add_parser("render");r.add_argument("plan",type=Path);r.add_argument("output",type=Path)
    n=sub.add_parser("narration");n.add_argument("plan",type=Path);n.add_argument("output",type=Path)
    a=parser.parse_args()
    if a.action=="library":result=library()
    elif a.action=="readiness":result=readiness()
    elif a.action=="demo":result=produce(demo(a.full_hd),a.output.parent,a.output)
    else:
        require(a.plan.stat().st_size<=8*1024*1024,"plan too large")
        data=json.loads(a.plan.read_text(encoding="utf-8"))
        result=produce(data,a.plan.parent,a.output) if a.action=="render" else synthesize(data,a.plan.parent,a.output)
    print(json.dumps(result,indent=2))
    return 2 if result.get("quality",{}).get("decision")=="NO-GO" else 0

if __name__=="__main__":
    raise SystemExit(main())
