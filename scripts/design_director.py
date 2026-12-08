"""V8: bounded, deterministic 2D camera direction and scene transitions."""
from .design_to_motion import require, integer
from .design_world import Drawing, build_world, plan_script, words
from .design_performance import sample_performance
from .world_engine_pro import enhanced_world
from .cinematic_camera import apply_camera
from .physics_engine import draw_physics

CAMERAS=("still","push","pull","pan-left","pan-right","parallax")
TRANSITIONS=("cut","dissolve","dip-black")
NEAR={"foreground","shadow","leg-left","leg-right","feet","torso","neck","head",
      "hair","eyes","brows","mouth","upper-arm","forearm","hand","object","weather-near","pro-foreground","pro-shadow","physics-body"}
FAR={"sky","distance","stars","planet","mountains","snow","buildings","windows","weather-far"}


def validate_shots(shots,worlds):
    require(isinstance(shots,list) and len(shots)<=40,"invalid shot track")
    if not shots:return []
    require(len(shots)==len(worlds),"one shot per world required")
    result=[]
    for i,(s,w) in enumerate(zip(shots,worlds)):
        require(isinstance(s,dict) and set(s)=={"start","camera","transition","frames","identityLock"},"invalid shot fields")
        require(type(s["start"]) is int and s["start"]==w["start"],"shot/world mismatch")
        require(s["camera"] in CAMERAS and s["transition"] in TRANSITIONS
                and type(s["identityLock"]) is bool,"unsupported shot setting")
        n=integer(s["frames"],0,min(24,(w["end"]-w["start"])//2))
        require((n==0)==(s["transition"]=="cut"),"cut must have zero duration")
        if n:
            require(n>=3 and i>0 and worlds[i-1]["end"]==w["start"],"transition needs adjacent previous scene")
        result.append(dict(s))
    return result


def direct_script(paragraphs,fps=24,seconds=2):
    p=plan_script(paragraphs,fps,seconds)
    shots=[]
    for i,(text,w) in enumerate(zip(paragraphs,p["worlds"])):
        tokens=words(text)
        camera=("pan-right" if tokens & {"direita"} else
                "pan-left" if tokens & {"esquerda"} else
                "pull" if tokens & {"afasta","revela","amplo","afastar"} else
                "push" if tokens & {"detalhe","aproxima","aproximar"} else
                "parallax" if w["environment"] in ("forest","mountains","city","beach","waterfall") else
                "push" if w["character"]!="none" else "still")
        n=min(12,fps//3,(w["end"]-w["start"])//2) if i else 0
        shots.append(dict(start=w["start"],camera=camera,transition="dissolve" if n else "cut",
                          frames=n,identityLock=True))
    p["shots"]=validate_shots(shots,p["worlds"])
    return p


def smooth(t):
    t=max(0,min(1,t))
    return t*t*(3-2*t)


def camera_values(mode,progress):
    t=smooth(progress)
    if mode=="push":return 1+.18*t,0
    if mode=="pull":return 1.18-.18*t,0
    if mode=="pan-left":return 1.16,.055*(2*t-1)
    if mode=="pan-right":return 1.16,.055*(1-2*t)
    if mode=="parallax":return 1.12,.045*(2*t-1)
    return 1,0


def camera_drawing(drawing,mode,progress):
    scale,shift=camera_values(mode,progress)
    w,h=drawing.w,drawing.h
    out=Drawing(w,h)
    for kind,xy,color,group in drawing.shapes:
        depth=(1.0 if group in NEAR else .30 if group in FAR else .65) if mode=="parallax" else 1
        dx=shift*w*depth
        def pt(x,y):return ((x-w/2)*scale+w/2+dx,(y-h/2)*scale+h/2)
        if kind=="polygon":coords=[pt(x,y) for x,y in xy]
        else:coords=(*pt(xy[0],xy[1]),*pt(xy[2],xy[3]))
        out.add(kind,coords,color,group)
    return out


def shot_drawing(world,shot,w,h,frame,fps,performance=None,pro=None,camera_pro=None,physics_pose=()):
    elapsed=frame-world["start"]
    progress=elapsed/max(1,world["end"]-world["start"]-1)
    drawing=(enhanced_world(world,pro,w,h,elapsed/fps,identity_lock=shot["identityLock"],performance=performance)
             if pro else build_world(world,w,h,elapsed/fps,identity_lock=shot["identityLock"],performance=performance))
    if physics_pose:
        draw_physics(drawing,physics_pose)
    if camera_pro:
        return apply_camera(drawing,camera_pro,elapsed,world["end"]-world["start"])
    return camera_drawing(drawing,shot["camera"],progress)


def directed_background(worlds,shots,w,h,frame,fps,performances=(),envelope=(),world_pro=(),camera_pro=(),physics_poses=(),visemes=()):
    """Transitions affect backgrounds only, not overlay text or storyboard layers."""
    from PIL import Image
    index=next((i for i,s in enumerate(worlds) if s["start"]<=frame<s["end"]),None)
    if index is None:return None
    world=worlds[index]
    performance=sample_performance(performances,frame,envelope,visemes)
    pro=world_pro[index] if world_pro else None
    camera=camera_pro[index] if camera_pro else None
    physics_pose=physics_poses[index][frame-world['start']] if physics_poses else ()
    if not shots:
        if camera or physics_pose:
            return shot_drawing(world,{"camera":"still","identityLock":False},w,h,frame,fps,performance,pro,camera,physics_pose).image()
        return (enhanced_world(world,pro,w,h,(frame-world["start"])/fps,performance=performance)
                if pro else build_world(world,w,h,(frame-world["start"])/fps,performance=performance)).image()
    shot=shots[index]
    current=shot_drawing(world,shot,w,h,frame,fps,performance,pro,camera).image()
    elapsed=frame-world["start"];n=shot["frames"]
    if not n or elapsed>=n:return current
    prev=worlds[index-1]
    previous=shot_drawing(prev,shots[index-1],w,h,prev["end"]-1,fps,sample_performance(performances,prev["end"]-1,envelope,visemes),world_pro[index-1] if world_pro else None,camera_pro[index-1] if camera_pro else None,physics_poses[index-1][-1] if physics_poses else ()).image()
    a=smooth(elapsed/(n-1))
    if shot["transition"]=="dissolve":return Image.blend(previous,current,a)
    black=Image.new("RGB",(w,h))
    mid=n//2
    if elapsed<=mid:return Image.blend(previous,black,smooth(elapsed/mid))
    return Image.blend(black,current,smooth((elapsed-mid)/(n-1-mid)))
