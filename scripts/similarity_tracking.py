"""Bounded image-based similarity tracking with rotation and scale."""
import math
def estimate(previous,current,box):
    import numpy as np
    from PIL import Image
    a=np.asarray(previous,dtype=np.float32);b=np.asarray(current,dtype=np.float32)
    if a.ndim!=2 or a.shape!=b.shape or max(a.shape)>1024 or not np.isfinite(a).all() or not np.isfinite(b).all():raise ValueError("Invalid input")
    x0,y0,x1,y1=box
    if not 0<=x0<x1<=a.shape[1] or not 0<=y0<y1<=a.shape[0] or not 32<=min(x1-x0,y1-y0)<=128 or max(x1-x0,y1-y0)>128:raise ValueError("Invalid patch")
    x,y=(x0+x1)/2,(y0+y1)/2
    yy,xx=np.mgrid[y0:y1:3,x0:x1:3];u=xx-x;v=yy-y
    ref=a[yy,xx];ref=ref-ref.mean();norm=np.linalg.norm(ref)
    if norm<1e-5:raise ValueError("Untextured patch")
    def score(dx,dy,angle,scale):
        r=math.radians(angle);c=math.cos(r)*scale;s=math.sin(r)*scale
        X=x+dx+c*u-s*v;Y=y+dy+s*u+c*v
        if X.min()<0 or Y.min()<0 or X.max()>=b.shape[1]-1 or Y.max()>=b.shape[0]-1:return -1.
        ix=X.astype(int);iy=Y.astype(int);fx=X-ix;fy=Y-iy
        p=(1-fy)*((1-fx)*b[iy,ix]+fx*b[iy,ix+1])+fy*((1-fx)*b[iy+1,ix]+fx*b[iy+1,ix+1]);p-=p.mean()
        return float((ref*p).sum()/max(1e-8,np.linalg.norm(p)*norm))
    coarse=[(score(dx,dy,ang,s),dx,dy,ang,s) for dx in range(-16,17,4) for dy in range(-16,17,4) for ang in (-12,-6,0,6,12) for s in (.9,1.,1.1)]
    _,dx,dy,ang,s=max(coarse)
    result=max((score(x,y,r,z),x,y,r,z) for x in range(dx-3,dx+4) for y in range(dy-3,dy+4) for r in range(ang-3,ang+4,2) for z in (s-.05,s,s+.05) if .8<=z<=1.2)
    q,dx,dy,angle,scale=result
    if q<.80:raise ValueError("Uncertain tracking")
    return {"dx":dx,"dy":dy,"angle":angle,"scale":round(scale,3),"correlation":round(q,5)}

def fixture():
    import numpy as np
    from PIL import Image,ImageDraw
    # Nonperiodic authored texture; known transform only used to evaluate result.
    rng=np.random.default_rng(32);a=Image.fromarray(rng.integers(0,256,(160,160),dtype=np.uint8)).filter(__import__("PIL.ImageFilter",fromlist=["GaussianBlur"]).GaussianBlur(1.5))
    dx,dy,angle,scale=8,-4,6,1.1
    r=math.radians(angle);c=math.cos(r)/scale;s=math.sin(r)/scale
    x=y=80
    b=a.transform(a.size,Image.Transform.AFFINE,(c,s,x-c*(x+dx)-s*(y+dy),-s,c,y+s*(x+dx)-c*(y+dy)),Image.Resampling.BILINEAR)
    result=estimate(a,b,[40,40,120,120])
    passed=abs(result["dx"]-dx)<=1 and abs(result["dy"]-dy)<=1 and abs(result["angle"]-angle)<=2 and abs(result["scale"]-scale)<=.051
    return {"passed":passed,"estimated":result,"expected":{"dx":dx,"dy":dy,"angle":angle,"scale":scale},"scope":"synthetic_pair_similarity_only"}
