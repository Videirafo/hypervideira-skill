"""Two-bone planar inverse kinematics for an authored wrist/ankle target."""
import math
from .design_to_motion import require


def solve(root,target,upper,lower,bend=1):
    require(all(type(v) in (int,float) and math.isfinite(v) for v in (*root,*target,upper,lower))
            and len(root)==len(target)==2 and upper>0 and lower>0 and bend in (-1,1),"invalid IK")
    dx,dy=target[0]-root[0],target[1]-root[1]
    d=math.hypot(dx,dy)
    direction=(dx/d,dy/d) if d>1e-9 else (1,0)
    reach=max(abs(upper-lower)+1e-8,min(upper+lower-1e-8,d))
    along=(upper*upper-lower*lower+reach*reach)/(2*reach)
    height=math.sqrt(max(0,upper*upper-along*along))
    x,y=direction
    elbow=(root[0]+x*along-y*height*bend,root[1]+y*along+x*height*bend)
    end=(root[0]+x*reach,root[1]+y*reach)
    return elbow,end,abs(reach-d)>1e-6
