"""Original portable articulated glTF primitive rig; no external assets."""
import argparse
import base64
import json
import math
from pathlib import Path
import struct

from .design_to_motion import require

MATERIALS={
    "skin":([.68,.43,.29,1],0,.82),
    "cloth":([.08,.30,.40,1],0,.9),
    "boots":([.06,.08,.12,1],.05,.65),
    "metal":([.48,.50,.56,1],.85,.24),
    "hair":([.09,.055,.035,1],0,.8),
}


def build_rig(environment="studio"):
    require(environment in ("studio","forest","city"),"unknown 3D environment")
    data=bytearray();views=[];accessors=[];nodes=[];meshes=[]
    def accessor(values,kind,component,bounds=False,target=None):
        width={"SCALAR":1,"VEC3":3,"VEC4":4}[kind]
        flat=[x for v in values for x in v] if width>1 else values
        while len(data)%4:data.append(0)
        start=len(data)
        data.extend(struct.pack("<"+("f" if component==5126 else "H")*len(flat),*flat))
        view=dict(buffer=0,byteOffset=start,byteLength=len(data)-start)
        if target:view["target"]=target
        views.append(view)
        a=dict(bufferView=len(views)-1,componentType=component,count=len(flat)//width,type=kind)
        if bounds:
            a["min"]=[min(flat[i::width]) for i in range(width)]
            a["max"]=[max(flat[i::width]) for i in range(width)]
        accessors.append(a);return len(accessors)-1
    # Face-split cube, flat normals, outward triangle winding.
    faces=[
        ((1,0,0),[(1,-1,-1),(1,1,-1),(1,1,1),(1,-1,1)]),
        ((-1,0,0),[(-1,-1,1),(-1,1,1),(-1,1,-1),(-1,-1,-1)]),
        ((0,1,0),[(-1,1,-1),(-1,1,1),(1,1,1),(1,1,-1)]),
        ((0,-1,0),[(-1,-1,1),(-1,-1,-1),(1,-1,-1),(1,-1,1)]),
        ((0,0,1),[(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]),
        ((0,0,-1),[(1,-1,-1),(-1,-1,-1),(-1,1,-1),(1,1,-1)])]
    pos=[];normal=[];indices=[]
    for n,vertices in faces:
        i=len(pos);pos.extend(tuple(x*.5 for x in v) for v in vertices)
        normal.extend([n]*4);indices.extend([i,i+1,i+2,i,i+2,i+3])
    p=accessor(pos,"VEC3",5126,True,34962);n=accessor(normal,"VEC3",5126,False,34962)
    ix=accessor(indices,"SCALAR",5123,False,34963)
    mats=[]
    for name,(color,metal,rough) in MATERIALS.items():
        mats.append({"name":name,"pbrMetallicRoughness":{"baseColorFactor":color,"metallicFactor":metal,"roughnessFactor":rough}})
        meshes.append({"name":name+" primitive","primitives":[{"attributes":{"POSITION":p,"NORMAL":n},"indices":ix,"material":len(mats)-1}]})
    def node(name,translation,children=None,mesh=None,scale=None):
        result={"name":name,"translation":translation}
        if children:result["children"]=children
        if mesh is not None:result["mesh"]=list(MATERIALS).index(mesh)
        if scale:result["scale"]=scale
        nodes.append(result);return len(nodes)-1
    def piece(name,xyz,size,mat):
        return node(name,xyz,mesh=mat,scale=size)
    eyes=[piece("eye_"+label,[side*.075,.16,.155],[.035,.035,.012],"hair") for side,label in ((-1,"left"),(1,"right"))]
    mouth=piece("mouth",[0,.085,.157],[.075,.018,.012],"hair")
    head=node("head_joint",[0,.47,0],[piece("head",[0,.13,0],[.32,.34,.30],"skin"),
        piece("hair",[0,.30,0],[.34,.09,.32],"hair"),*eyes,mouth])
    torso=piece("torso",[0,.22,0],[.50,.44,.25],"cloth")
    arms=[];elbows=[]
    for side,label in ((-1,"left"),(1,"right")):
        fore=node(label+"_elbow",[0,-.30,0],[piece(label+"_forearm",[0,-.13,0],[.12,.26,.13],"cloth"),
            piece(label+"_hand",[0,-.29,0],[.12,.12,.12],"skin")])
        arm=node(label+"_shoulder",[side*.30,.38,0],[piece(label+"_upper_arm",[0,-.15,0],[.14,.30,.14],"cloth"),fore])
        elbows.append(fore);arms.append(arm)
    legs=[];knees=[]
    for side,label in ((-1,"left"),(1,"right")):
        shin=node(label+"_knee",[0,-.34,0],[piece(label+"_shin",[0,-.16,0],[.17,.32,.17],"boots"),
            piece(label+"_foot",[0,-.34,.07],[.18,.12,.29],"boots")])
        thigh=node(label+"_hip",[side*.14,0,0],[piece(label+"_thigh",[0,-.17,0],[.19,.34,.19],"cloth"),shin])
        knees.append(shin);legs.append(thigh)
    root=node("character_root",[0,.74,0],[torso,head,*arms,*legs])
    # Rigid articulated nodes, not a skinned mesh or deformable facial rig.
    times=accessor([0.,.5,1.,1.5,2.],"SCALAR",5126,True)
    def quat(axis,angle):
        a=math.radians(angle)/2
        return tuple(x*math.sin(a) for x in axis)+(math.cos(a),)
    clips=[]
    for name,channels in (("walk",[(arms[0],(1,0,0),[0,28,0,-28,0]),
        (arms[1],(1,0,0),[0,-28,0,28,0]),(legs[0],(1,0,0),[0,-24,0,24,0]),
        (legs[1],(1,0,0),[0,24,0,-24,0]),(knees[0],(1,0,0),[0,20,0,5,0]),(knees[1],(1,0,0),[0,5,0,20,0])]),
        ("wave",[(arms[1],(0,0,1),[0,115,115,115,0]),(elbows[1],(0,0,1),[0,12,48,12,0]),
                 (head,(0,0,1),[0,-5,0,-5,0])])):
        samplers=[];out=[]
        for target,axis,angles in channels:
            q=accessor([quat(axis,a) for a in angles],"VEC4",5126)
            samplers.append({"input":times,"output":q,"interpolation":"LINEAR"})
            out.append({"sampler":len(samplers)-1,"target":{"node":target,"path":"rotation"}})
        clips.append({"name":name,"samplers":samplers,"channels":out})
    samplers=[];channels=[]
    for target,scales in [(e,[(.035,.035,.012),(.035,.035,.012),(.035,.003,.012),(.035,.035,.012),(.035,.035,.012)]) for e in eyes]+[
            (mouth,[(.075,.018,.012),(.10,.032,.012),(.08,.055,.012),(.10,.032,.012),(.075,.018,.012)])]:
        idx=accessor(scales,"VEC3",5126)
        samplers.append({"input":times,"output":idx,"interpolation":"LINEAR"})
        channels.append({"sampler":len(samplers)-1,"target":{"node":target,"path":"scale"}})
    clips.append({"name":"expression","samplers":samplers,"channels":channels})
    scene_nodes=[root,piece("ground",[0,-.06,0],[12,.12,12],"boots")]
    if environment=="studio":
        scene_nodes.extend([piece("backdrop",[0,2,-2],[6,4,.12],"cloth"),
                            piece("podium",[1,.45,-.6],[.55,.9,.55],"metal")])
    elif environment=="forest":
        for i in range(6):
            x=(i-2.5)*1.3;z=-2-(i%2)*1.1
            scene_nodes.extend([piece("trunk"+str(i),[x,.7,z],[.20,1.4,.20],"hair"),
                                piece("canopy"+str(i),[x,1.7,z],[.85,1,.85],"cloth")])
    else:
        for i in range(7):
            height=1.2+(i%3)*.7
            scene_nodes.append(piece("building"+str(i),[(i-3)*1.1,height/2,-3],[.8,height,.8],"metal"))
    lights=[{"type":"point","color":[1,.83,.66],"intensity":70},
            {"type":"point","color":[.65,.82,1],"intensity":35},
            {"type":"point","color":[1,1,1],"intensity":45}]
    for i,pos in enumerate(([2,3,3],[-3,2,1],[0,3,-2])):
        idx=node("light_"+str(i),pos)
        nodes[idx]["extensions"]={"KHR_lights_punctual":{"light":i}}
        scene_nodes.append(idx)
    return {"asset":{"version":"2.0","generator":"Creative Studio original rigid rig"},
        "extensionsUsed":["KHR_lights_punctual"],"extensions":{"KHR_lights_punctual":{"lights":lights}},
        "scene":0,"scenes":[{"nodes":scene_nodes}],"nodes":nodes,"meshes":meshes,
        "materials":mats,"accessors":accessors,"bufferViews":views,"animations":clips,
        "buffers":[{"byteLength":len(data),"uri":"data:application/octet-stream;base64,"+base64.b64encode(data).decode("ascii")}]}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--environment",choices=["studio","forest","city"],default="studio")
    args=parser.parse_args()
    require(args.output.suffix.lower()==".gltf" and not args.output.is_symlink(),"new glTF required")
    with args.output.open("x",encoding="utf-8") as f:json.dump(build_rig(args.environment),f,indent=2)
    print(json.dumps({"format":"glTF 2.0","rig":"rigid articulated primitives","external_runtime_verified":False}))


if __name__=="__main__":
    main()
