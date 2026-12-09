"""Offline structural validation. No rendering, downloads or execution of imported data."""
import json
import math
import sys
from pathlib import PurePosixPath, PureWindowsPath, Path

def validate(p):
    errors = []
    def need(ok, message):
        if not ok:
            errors.append(message)
    def integer(v):
        return type(v) is int
    def arr(obj, key):
        v = obj.get(key)
        if not isinstance(v, list):
            errors.append(f"{key}: expected array")
            return []
        if not all(isinstance(x, dict) for x in v):
            errors.append(f"{key}: expected object entries")
        return [x for x in v if isinstance(x, dict)]
    def interval(x, tag):
        a,b=x.get("start"),x.get("end")
        ok=integer(a) and integer(b) and integer(total) and 0<=a<b<=total
        need(ok, f"{tag}: invalid interval")
        return ok
    def index(items, tag):
        result={}
        for x in items:
            k=x.get("id")
            if not isinstance(k,str) or not k or k in result:
                errors.append(f"{tag}: missing or duplicate ID")
            else:
                result[k]=x
        return result
    if not isinstance(p,dict):
        return ["expected object"]
    need(p.get("schema")=="creative-editing/1","unsupported schema")
    total=p.get("durationFrames")
    need(integer(total) and 0<total<=216000,"invalid duration")
    need(integer(p.get("fps")) and 1<=p["fps"]<=120,"invalid fps")
    need(all(integer(p.get(k)) and 1<=p[k]<=8192 for k in ("width","height")),"invalid resolution")
    need(p.get("format") in ("dynamism","dialogue","telepathy"),"unknown format")
    need(p.get("palette") in ("energy","reflection","technology","cinematic","delicate"),"unknown palette")
    assets=index(arr(p,"assets"),"assets")
    for k,a in assets.items():
        path=a.get("path")
        ok=isinstance(path,str) and bool(path) and not any(c in path for c in ("\\",":","\0"))
        if ok:
            pp=PurePosixPath(path)
            ok=not pp.is_absolute() and not PureWindowsPath(path).drive and ".." not in pp.parts and bool(pp.parts)
        need(ok,f"asset {k}: unsafe path")
        need(a.get("rights") in ("original","licensed","pending"),f"asset {k}: invalid rights")
    scenes=arr(p,"scenes"); scene_ids=index(scenes,"scenes")
    last=0
    allowed=("background","character","insert","overlay","lettering","caption")
    for s in scenes:
        if interval(s,"scene"):
            need(s["start"]==last,"scene gap or overlap")
            last=s["end"]
        need(isinstance(s.get("action"),str) and bool(s["action"].strip()),"missing scene action")
        layers=s.get("layers")
        need(isinstance(layers,list) and all(isinstance(x,str) and x in allowed for x in layers) and len(set(layers))==len(layers) and layers==sorted(layers,key=allowed.index),"invalid layer order")
    need(bool(scenes) and last==total,"scenes must cover timeline")
    audio=arr(p,"audio"); audio_ids=index(audio,"audio")
    voices=[]
    for a in audio:
        valid=interval(a,"audio")
        aid=a.get("assetId")
        need(isinstance(aid,str) and aid in assets,"unknown audio asset")
        kind=a.get("kind")
        need(kind in ("voice","music","sfx"),"invalid audio kind")
        gain=a.get("gainDb")
        need(type(gain) in (int,float) and -80<=gain<=0,"invalid audio gain")
        if valid and kind=="voice":
            voices.append((a["start"],a["end"]))
        if kind=="sfx":
            t=a.get("triggerFrame")
            need(valid and integer(t) and a["start"]<=t<a["end"],"unbound sound effect")
    voices.sort()
    for left,right in zip(voices,voices[1:]):
        need(left[1]<=right[0],"overlapping voice tracks")
    end=0
    captions=arr(p,"captions")
    for c in captions:
        if interval(c,"caption"):
            need(c["start"]>=end,"caption overlap")
            end=c["end"]
        need(isinstance(c.get("text"),str) and bool(c["text"].strip()),"empty caption")
    for j in arr(p,"jCuts"):
        sid,aid=j.get("sceneId"),j.get("audioId")
        s=scene_ids.get(sid) if isinstance(sid,str) else None
        a=audio_ids.get(aid) if isinstance(aid,str) else None
        lead=j.get("leadFrames")
        need(p.get("decupagemLocked") is True,"J-cut requires locked decupagem")
        ok=s is not None and a is not None and integer(lead) and lead>0
        if ok:
            ok=interval(s,"J-cut scene") and interval(a,"J-cut voice") and a.get("kind")=="voice" and a["start"]==s["start"]-lead and a["end"]==s["end"]
        need(ok,"invalid J-cut sync")
    status=p.get("status")
    need(status in ("draft","review"),"invalid status")
    if status=="review":
        need(bool(voices) and bool(captions),"review requires voice and captions")
        need(all(a.get("rights") in ("original","licensed") for a in assets.values()),"unresolved rights")
        r=p.get("review")
        need(isinstance(r,dict) and all(r.get(k) is True for k in ("visual","listening","alignment")),"review flags missing")
    return errors

def main():
    if len(sys.argv)!=2:
        print("usage: validate.py PLAN.json",file=sys.stderr)
        return 2
    try:
        errors=validate(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
    except (OSError,ValueError,TypeError) as e:
        errors=[str(e)]
    if errors:
        print("\n".join(errors),file=sys.stderr)
        return 1
    print("CREATIVE_EDITING_STRUCTURE_PASS (not render or approval)")
    return 0

if __name__=="__main__":
    sys.exit(main())
