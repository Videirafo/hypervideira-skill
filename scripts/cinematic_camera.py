"""Deterministic 2.5D camera keyframes and tracking for procedural worlds."""
import math
from .design_to_motion import require, integer
from .design_world import Drawing

EASINGS=("linear","smooth","ease-in","ease-out")
TARGETS=("manual","character","face","object")
NEAR={"foreground","shadow","leg-left","leg-right","feet","torso","neck","head",
      "hair","eyes","brows","mouth","upper-arm","forearm","hand","object",
      "weather-near","pro-foreground","pro-shadow","physics-body"}
FAR={"sky","distance","stars","planet","mountains","snow","buildings","windows","weather-far"}
TARGET_GROUPS={"face":{"head","hair","eyes","brows","mouth"},
               "character":{"head","torso","leg-left","leg-right","feet"},
               "object":{"object"}}


def number(x,low,high):
    require(type(x) in (int,float) and math.isfinite(x) and low<=x<=high,
            "invalid camera value")
    return float(x)


def validate_camera(track,worlds):
    require(isinstance(track,list),"invalid cameraPro track")
    if not track:
        return []
    require(len(track)==len(worlds) and len(track)<=40,"cameraPro must match worlds")
    result=[]
    for item,world in zip(track,worlds):
        require(isinstance(item,dict) and set(item)=={"start","target","parallax","orbit","keyframes"},
                "invalid cameraPro fields")
        require(type(item["start"]) is int and item["start"]==world["start"],"camera start mismatch")
        target=item["target"]
        require(isinstance(target,str) and target in TARGETS,"invalid tracking target")
        require(target not in ("face","character") or world["character"]!="none","character missing")
        require(target!="object" or world["object"]!="none","object missing")
        require(type(item["parallax"]) is bool,"invalid parallax")
        orbit=number(item["orbit"],0,.08)
        require(not orbit or item["parallax"],"orbit simulation needs parallax")
        keys=item["keyframes"]
        duration=world["end"]-world["start"]
        require(isinstance(keys,list) and 1<=len(keys)<=64,"invalid keyframe count")
        parsed=[];last=-1
        for k in keys:
            require(isinstance(k,dict) and set(k)=={"frame","x","y","zoom","easing"},"invalid keyframe")
            frame=integer(k["frame"],last+1,duration-1)
            require(isinstance(k["easing"],str) and k["easing"] in EASINGS,"invalid easing")
            parsed.append(dict(frame=frame,x=number(k["x"],-.5,.5),y=number(k["y"],-.5,.5),
                               zoom=number(k["zoom"],1,4),easing=k["easing"]))
            last=frame
        require(parsed[0]["frame"]==0 and (len(parsed)==1 or last==duration-1),
                "camera keyframes must cover the shot")
        result.append(dict(item,keyframes=parsed,orbit=orbit))
    return result


def ease(t,mode):
    if mode=="smooth":return t*t*(3-2*t)
    if mode=="ease-in":return t*t
    if mode=="ease-out":return 1-(1-t)**2
    return t


def sample(keys,frame):
    for a,b in zip(keys,keys[1:]):
        if a["frame"]<=frame<=b["frame"]:
            t=ease((frame-a["frame"])/(b["frame"]-a["frame"]),b["easing"])
            return tuple(a[k]+(b[k]-a[k])*t for k in ("x","y","zoom"))
    key=keys[0] if frame<keys[0]["frame"] else keys[-1]
    return tuple(key[k] for k in ("x","y","zoom"))


def target_center(drawing,target):
    if target=="manual":
        return drawing.w/2,drawing.h/2
    points=[]
    for kind,xy,_,group in drawing.shapes:
        if group in TARGET_GROUPS[target]:
            points.extend(xy if kind=="polygon" else [xy[:2],xy[2:]])
    require(bool(points),"tracking target has no geometry")
    return ((min(x for x,y in points)+max(x for x,y in points))/2,
            (min(y for x,y in points)+max(y for x,y in points))/2)


def apply_camera(drawing,settings,frame,duration):
    w,h=drawing.w,drawing.h
    x,y,zoom=sample(settings["keyframes"],frame)
    cx,cy=target_center(drawing,settings["target"])
    # x/y are normalized offsets from the tracked center, or canvas center in manual mode.
    # Clamp the viewport inside the base canvas to avoid revealing empty edges.
    def clamp(v,limit):return max(-limit,min(limit,v))
    progress=frame/max(1,duration-1)
    arc=settings["orbit"]*math.sin(2*math.pi*progress)
    dx=clamp((w/2-cx-x*w)*zoom+arc*w,(zoom-1)*w/2)
    dy=clamp((h/2-cy-y*h)*zoom,(zoom-1)*h/2)
    out=Drawing(w,h)
    for kind,xy,color,group in drawing.shapes:
        depth=(1 if group in NEAR else .3 if group in FAR else .65) if settings["parallax"] else 1
        def point(px,py):
            return ((px-w/2)*zoom+w/2+dx*depth,(py-h/2)*zoom+h/2+dy*depth)
        coords=[point(*pt) for pt in xy] if kind=="polygon" else (*point(*xy[:2]),*point(*xy[2:]))
        out.add(kind,coords,color,group)
    return out
