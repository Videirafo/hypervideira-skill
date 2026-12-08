"""Optional deterministic depth, lighting, atmosphere and prop motion for existing worlds."""
import math
import random
from .design_to_motion import require, integer
from .design_world import Drawing, build_world

LIGHTS = {"day": ((255,255,255), 0.0), "sunset": ((209,121,75), .26),
          "night": ((18,28,62), .55)}
WEATHER = ("clear", "rain", "snow", "dust")
PROP_MOTIONS = ("still", "float", "sway", "pulse")
OUTDOOR = {"beach","waterfall","mountains","city","forest","neutral"}
FIELDS = {"start","lighting","weather","particles","seed","foreground","propMotion"}
IDENTITY = {"shadow","leg-left","leg-right","feet","torso","neck","head","hair",
            "eyes","brows","mouth","upper-arm","forearm","hand","object"}


def validate_pro(track, worlds):
    require(isinstance(track,list), "invalid worldPro track")
    if not track:
        return []
    require(len(track)==len(worlds) and len(track)<=40,"worldPro must match worlds")
    result=[]
    for item,world in zip(track,worlds):
        require(isinstance(item,dict) and set(item)==FIELDS,"invalid worldPro fields")
        require(type(item["start"]) is int and item["start"]==world["start"],"worldPro start mismatch")
        for key,options in (("lighting",LIGHTS),("weather",WEATHER),("propMotion",PROP_MOTIONS)):
            require(isinstance(item[key],str) and item[key] in options,"unsupported worldPro preset")
        count=integer(item["particles"],0,60)
        integer(item["seed"],0,65535)
        require(type(item["foreground"]) is bool,"invalid foreground switch")
        require((count==0)==(item["weather"]=="clear"),"weather particle mismatch")
        require(item["weather"]=="clear" or world["environment"] in OUTDOOR,"outdoor weather only")
        require(item["propMotion"]=="still" or world["object"]!="none","prop motion needs object")
        result.append(dict(item))
    return result


def tint(color, lighting):
    rgb, factor=LIGHTS[lighting]
    original=tuple(int(color[i:i+2],16) for i in (1,3,5))
    return "#"+"".join(f"{round(a*(1-factor)+b*factor):02X}" for a,b in zip(original,rgb))


def transformed(shape, move):
    kind,xy,color,group=shape
    if kind=="polygon":
        coords=[move(x,y) for x,y in xy]
    else:
        coords=(*move(xy[0],xy[1]),*move(xy[2],xy[3]))
    return kind,coords,color,group


def enhanced_world(spec, settings, w,h,t,identity_lock=False,performance=None):
    base=build_world(spec,w,h,t,identity_lock=identity_lock,performance=performance)
    light=settings["lighting"]
    result=Drawing(w,h)
    motion=settings["propMotion"]
    phase=2*math.pi*t
    x0=w*(.70 if spec["character"]!="none" else .5)
    y0=.63*h
    unit=min(w,h)
    shiftx=.018*w*math.sin(phase*.6) if motion=="sway" else 0
    shifty=.018*h*math.sin(phase*.7) if motion=="float" else 0
    scale=1+.05*math.sin(phase*.8) if motion=="pulse" else 1
    for shape in base.shapes:
        kind,xy,color,group=shape
        if group=="object":
            kind,xy,color,group=transformed(shape,lambda x,y:(x0+(x-x0)*scale+shiftx,y0+(y-y0)*scale+shifty))
        elif group not in IDENTITY:
            color=tint(color,light)
        result.add(kind,xy,color,group)
    scenery=[shape for shape in result.shapes if shape[3] not in IDENTITY]
    actors=[shape for shape in result.shapes if shape[3] in IDENTITY]
    result.shapes=scenery
    if light!="day" and spec["character"]!="none":
        shadow=next((shape for shape in actors if shape[3]=="shadow"),None)
        if shadow:
            x,y,X,Y=shadow[1]
            reach=unit*(.30 if light=="sunset" else .11)
            result.poly([(x,(y+Y)/2),(X,(y+Y)/2),(X+reach,Y+reach*.20),(x+reach,Y+reach*.20)],
                        tint("#263B40",light),"pro-shadow")
    # Frame-local weather with persistent, independently seeded particle parameters.
    rng=random.Random(settings["seed"])
    weather=settings["weather"]
    for i in range(settings["particles"]):
        x0p,y0p=rng.random(),rng.random()
        speed=.12+.28*rng.random()
        x=(x0p+t*(.10 if weather=="rain" else .025))%1*w
        y=(y0p+t*(speed*2 if weather=="rain" else speed*.4))%1*h
        size=unit*(.003+.005*rng.random())
        layer="weather-near" if i%3==0 else "weather-far"
        color=tint("#E5F0F2" if weather!="dust" else "#D6B88B",light)
        if weather=="rain":
            result.poly([(x,y),(x+size*.65,y),(x-2*size,y+5*size),(x-2.6*size,y+5*size)],color,layer)
        else:
            result.oval(x,y,size*1.4,size*1.4,color,layer)
    near=[shape for shape in result.shapes if shape[3]=="weather-near"]
    result.shapes=[shape for shape in result.shapes if shape[3]!="weather-near"]+actors+near
    if settings["foreground"]:
        color=tint("#233D42",light)
        for side in (-1,1):
            edge=0 if side<0 else w
            result.poly([(edge,.78*h),(edge-side*.075*w,.89*h),
                         (edge-side*.035*w,h),(edge,h)],color,"pro-foreground")
            result.oval(edge-side*.08*w-.04*w,.93*h,.08*w,.08*h,color,"pro-foreground")
    return result
