"""Portable relative-depth mesh and perspective camera path; no invented back geometry."""
import json
import math
from pathlib import Path
import struct
import tempfile
from .creative_production import private_root, sha

def mesh(depth,step=8):
    import numpy as np
    d=np.asarray(depth,dtype=np.float32)
    if d.ndim!=2 or not np.isfinite(d).all() or d.min()<0 or d.max()>1 or min(d.shape)<4 or max(d.shape)>2048 or type(step) is not int or not 4<=step<=32:raise ValueError("Invalid relative-depth map")
    h,w=d.shape;ys=list(range(0,h,step));xs=list(range(0,w,step))
    if ys[-1]!=h-1:ys.append(h-1)
    if xs[-1]!=w-1:xs.append(w-1)
    if len(xs)*len(ys)>65535:raise ValueError("Mesh exceeds vertex budget")
    vertices=[];uv=[];values=[];focal=.9*w
    for y in ys:
        for x in xs:
            value=float(d[y,x]);z=2.0+2.0*(1-value)
            vertices.append([(x-(w-1)/2)*z/focal,((h-1)/2-y)*z/focal,-z]);uv.append([x/(w-1),y/(h-1)]);values.append(value)
    faces=[];n=len(xs)
    for y in range(len(ys)-1):
        for x in range(n-1):
            a=y*n+x;b=a+1;c=a+n;e=c+1
            for face in ((a,c,b),(b,c,e)):
                if max(values[i] for i in face)-min(values[i] for i in face)<=.15:faces.append(list(face))
    if not faces:raise ValueError("No continuous surface")
    return {"schema":"videira-depth-mesh/1","vertices":vertices,"uv":uv,"triangles":faces,"source_size":[w,h],"depth":"relative_single_view","occluded_geometry":"unknown"}

def camera_path(frames=60):
    if type(frames) is not int or not 30<=frames<=300:raise ValueError("Invalid frame count")
    return {"schema":"videira-depth-camera/1","fps":30,"frames":frames,"fov":44,"near":.1,"far":30,
        "keys":[{"frame":0,"position":[0,0,0],"target":[0,0,-3]},{"frame":frames//2,"position":[.12,.02,.04],"target":[0,0,-3]},{"frame":frames-1,"position":[0,0,0],"target":[0,0,-3]}],"projection":"perspective"}

def glb(data):
    import numpy as np
    v=np.asarray(data["vertices"],dtype="<f4");uv=np.asarray(data["uv"],dtype="<f4");idx=np.asarray(data["triangles"],dtype="<u2").reshape(-1)
    chunks=[v.tobytes(),uv.tobytes(),idx.tobytes()];blob=b"";views=[]
    for i,chunk in enumerate(chunks):
        views.append({"buffer":0,"byteOffset":len(blob),"byteLength":len(chunk),"target":34963 if i==2 else 34962});blob+=chunk+b"\0"*((-len(chunk))%4)
    doc={"asset":{"version":"2.0","generator":"HyperVideiraDepth"},"buffers":[{"byteLength":len(blob)}],"bufferViews":views,
         "accessors":[{"bufferView":0,"componentType":5126,"count":len(v),"type":"VEC3","min":v.min(0).tolist(),"max":v.max(0).tolist()},{"bufferView":1,"componentType":5126,"count":len(uv),"type":"VEC2"},{"bufferView":2,"componentType":5123,"count":len(idx),"type":"SCALAR"}],
         "meshes":[{"primitives":[{"attributes":{"POSITION":0,"TEXCOORD_0":1},"indices":2}]}],"nodes":[{"mesh":0}],"scenes":[{"nodes":[0]}],"scene":0}
    j=json.dumps(doc,separators=(",",":"),allow_nan=False).encode();j+=b" "*((-len(j))%4)
    return struct.pack("<4sII",b"glTF",2,12+8+len(j)+8+len(blob))+struct.pack("<I4s",len(j),b"JSON")+j+struct.pack("<I4s",len(blob),b"BIN\0")+blob

def qualify(root):
    import numpy as np
    from PIL import Image
    root=private_root(root);work=Path(tempfile.mkdtemp(prefix="geometry-",dir=root))
    with Image.open(root/"neural-6pi_ol2d"/"depth.png") as im:depth=np.asarray(im,dtype=np.float32)/65535
    data=mesh(depth);camera=camera_path()
    for name,obj in (("mesh.json",data),("camera.json",camera)):
        (work/name).write_text(json.dumps(obj,separators=(",",":")),encoding="utf-8")
    (work/"mesh.glb").write_bytes(glb(data))
    result={"passed":True,"vertices":len(data["vertices"]),"triangles":len(data["triangles"]),"camera_frames":camera["frames"],"mesh_sha256":sha(work/"mesh.glb"),"artifact":work.name,"geometry":"visible_surface_only","rendered_in_studio":False,"publication_authorized":False}
    (work/"receipt.json").write_text(json.dumps(result,indent=2),encoding="utf-8");return result
