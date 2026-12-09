"""Authorized single-view face surface approximation; no identity recognition."""
import argparse,json,math
from pathlib import Path
from .intelligence_lab_v16 import require,check_file,sha,write_json

def surface(points,width,height):
    import numpy as np
    from scipy.spatial import Delaunay
    require(len(points)==478 and width>0 and height>0,"478-point facial landmarks required")
    xyz=np.array(points,dtype=float)
    require(xyz.shape==(478,3) and np.isfinite(xyz).all(),"invalid geometry")
    xy=xyz[:,:2]*[width,height]
    center=xy.mean(axis=0);size=np.ptp(xy[:,0]);require(size>1,"degenerate face")
    vertices=np.column_stack(((xy[:,0]-center[0])/size,-(xy[:,1]-center[1])/size,-(xyz[:,2]-xyz[:,2].mean())*width/size))
    faces=Delaunay(xy).simplices
    require(len(faces)>400,"insufficient surface")
    # Winding in the flipped Y plane; only a front surface, not a closed head.
    tris=[]
    for a,b,c in faces:
        if np.cross(vertices[b]-vertices[a],vertices[c]-vertices[a])[2]<0:b,c=c,b
        tris.append([int(a),int(b),int(c)])
    return vertices.tolist(),tris

def build(reference,model,out,approved=False):
    require(approved is True,"authorized reference required")
    reference=check_file(reference,20*1024*1024);model=check_file(model,64*1024*1024)
    require(reference.suffix.lower() in (".png",".jpg",".jpeg"),"image required")
    import cv2,mediapipe as mp
    from mediapipe.tasks import python
    from mediapipe.tasks.python import vision
    im=cv2.imread(str(reference));require(im is not None,"decode failed")
    h,w=im.shape[:2];require(h*w<=16000000,"image limit")
    opts=vision.FaceLandmarkerOptions(base_options=python.BaseOptions(model_asset_path=str(model)),running_mode=vision.RunningMode.IMAGE,num_faces=2)
    with vision.FaceLandmarker.create_from_options(opts) as landmarker:
        result=landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=cv2.cvtColor(im,cv2.COLOR_BGR2RGB)))
    require(len(result.face_landmarks)==1,"exactly one visible face required")
    v,f=surface([(x.x,x.y,x.z) for x in result.face_landmarks[0]],w,h)
    out=Path(out);require(out.suffix==".obj" and not out.exists() and not out.with_suffix(".json").exists(),"new OBJ required")
    with out.open("x",encoding="ascii") as stream:
        stream.write("# Approximate front surface, no texture or full-head reconstruction\n")
        for x,y,z in v:stream.write(f"v {x:.6f} {y:.6f} {z:.6f}\n")
        for a,b,c in f:stream.write(f"f {a+1} {b+1} {c+1}\n")
    receipt={"schema":"videira.face-surface/1","reference_sha256":sha(reference),"model_sha256":sha(model),"mesh_sha256":sha(out),"vertices":len(v),"triangles":len(f),"method":"single_view_landmark_triangulation","authorization":"operator_attested","texture":False,"closed_head":False,"rigged":False,"likeness_verified":False,"publication_authorized":False}
    write_json(out.with_suffix(".json"),receipt);return receipt
def main():
    p=argparse.ArgumentParser();p.add_argument("--reference",required=True);p.add_argument("--model",required=True);p.add_argument("--output",required=True);p.add_argument("--approve-source",action="store_true");a=p.parse_args();print(json.dumps(build(a.reference,a.model,a.output,a.approve_source)))
if __name__=="__main__":main()
