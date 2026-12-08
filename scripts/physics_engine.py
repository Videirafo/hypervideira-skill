"""Bounded deterministic 2D circle dynamics and frame-indexed impact cues."""
import math
import re
from .design_to_motion import require, integer

FIELDS={"start","gravity","floor","friction","bodies"}
BODY={"id","x","y","vx","vy","radius","color","bounce"}


def number(v,lo,hi):
    require(type(v) in (int,float) and math.isfinite(v) and lo<=v<=hi,"invalid physics value")
    return float(v)


def validate_physics(track,worlds,w,h,fps):
    require(isinstance(track,list),"invalid physics track")
    if not track:
        return []
    require(len(track)==len(worlds) and len(track)<=40 and 1<=fps<=60,
            "physics track must match worlds")
    require(sum(s["end"]-s["start"] for s in worlds)<=fps*60,"physics duration limit")
    result=[]
    for item,world in zip(track,worlds):
        require(isinstance(item,dict) and set(item)==FIELDS,"invalid physics fields")
        require(type(item["start"]) is int and item["start"]==world["start"],"physics start mismatch")
        floor=number(item["floor"],.2,1)*h/w
        gravity=number(item["gravity"],0,6)
        friction=number(item["friction"],0,4)
        bodies=item["bodies"]
        require(isinstance(bodies,list) and len(bodies)<=12,"invalid bodies")
        seen=set();parsed=[]
        for b in bodies:
            require(isinstance(b,dict) and set(b)==BODY,"invalid body")
            name=b["id"]
            require(isinstance(name,str) and re.fullmatch(r"[a-zA-Z0-9_-]{1,32}",name)
                    and name not in seen,"invalid body ID")
            seen.add(name)
            radius=number(b["radius"],.01,min(.15,floor/3))
            x=number(b["x"],radius,1-radius);y=number(b["y"],radius,floor-radius)
            require(isinstance(b["color"],str) and re.fullmatch(r"#[0-9a-fA-F]{6}",b["color"]),"invalid color")
            require(all(math.hypot(x-a["x"],y-a["y"])>=radius+a["radius"]-1e-9 for a in parsed),
                    "initial bodies overlap")
            parsed.append(dict(b,x=x,y=y,radius=radius,vx=number(b["vx"],-3,3),
                               vy=number(b["vy"],-3,3),bounce=number(b["bounce"],0,.95)))
        result.append(dict(start=item["start"],floor=floor,gravity=gravity,
                           friction=friction,bodies=parsed))
    return result


def wall(b,floor):
    speed=0.0;r=b["radius"]
    for pos,vel,lo,hi in (("x","vx",r,1-r),("y","vy",r,floor-r)):
        if b[pos]<lo:
            b[pos]=lo
            if b[vel]<0:
                speed=max(speed,-b[vel]);b[vel]*=-b["bounce"]
        elif b[pos]>hi:
            b[pos]=hi
            if b[vel]>0:
                speed=max(speed,b[vel]);b[vel]*=-b["bounce"]
    return speed


def collide(a,b):
    dx,dy=b["x"]-a["x"],b["y"]-a["y"]
    dist=math.hypot(dx,dy);limit=a["radius"]+b["radius"]
    if dist>=limit:
        return 0.0
    nx,ny=(dx/dist,dy/dist) if dist>1e-12 else (1.,0.)
    separation=(limit-dist)/2
    a["x"]-=nx*separation;a["y"]-=ny*separation
    b["x"]+=nx*separation;b["y"]+=ny*separation
    relative=(b["vx"]-a["vx"])*nx+(b["vy"]-a["vy"])*ny
    if relative>=0:
        return 0.0
    impulse=-relative*(1+min(a["bounce"],b["bounce"]))/2
    a["vx"]-=impulse*nx;a["vy"]-=impulse*ny
    b["vx"]+=impulse*nx;b["vy"]+=impulse*ny
    return -relative


def bake(settings,world,fps):
    bodies=[dict(b) for b in settings["bodies"]]
    frames=world["end"]-world["start"]
    steps=math.ceil(240/fps);dt=1/(fps*steps)
    snapshots=[];events=[];last=-fps
    for f in range(frames):
        strongest=0.
        if f:
            for _ in range(steps):
                for b in bodies:
                    b["vy"]=min(3.,b["vy"]+settings["gravity"]*dt)
                    b["vx"]*=math.exp(-settings["friction"]*dt)
                    b["x"]+=b["vx"]*dt;b["y"]+=b["vy"]*dt
                    strongest=max(strongest,wall(b,settings["floor"]))
                for i,a in enumerate(bodies):
                    for b in bodies[i+1:]:
                        strongest=max(strongest,collide(a,b))
                for b in bodies:
                    strongest=max(strongest,wall(b,settings["floor"]))
        snapshots.append(tuple((b["x"],b["y"],b["radius"],b["color"]) for b in bodies))
        if strongest>=.30 and f-last>=max(1,math.ceil(fps*.15)):
            events.append(dict(kind="impact",frame=world["start"]+f,gain=round(min(.65,strongest*.18),3)))
            last=f
    return snapshots,events


def bake_track(settings,worlds,fps,total_frames):
    if not settings:
        return [],[]
    poses=[];events=[]
    for item,world in zip(settings,worlds):
        state,cues=bake(item,world,fps)
        poses.append(state);events.extend(cues)
    # Existing mixer requires complete 0.5-second impact samples and at most 120 events.
    usable=[e for e in events if e["frame"]+math.ceil(fps*.5)<=total_frames]
    return poses,usable[:120]


def draw_physics(drawing,snapshot):
    for x,y,r,color in snapshot:
        w=drawing.w
        drawing.oval((x-r)*w,(y-r)*w,2*r*w,2*r*w,color,"physics-body")
    return drawing
