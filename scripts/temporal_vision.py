"""Bounded temporal matting and reconstruction from observed pixels."""
import json
from pathlib import Path
import tempfile
from .neural_vision import subject_alpha, mask_quality, PINNED_MODELS
from .creative_production import private_root, sha

def shift(array, dx, dy):
    import numpy as np
    if type(dx) is not int or type(dy) is not int: raise ValueError("Integer displacement required")
    h,w=array.shape[:2]; out=np.zeros_like(array)
    x0,x1=max(0,-dx),min(w,w-dx); y0,y1=max(0,-dy),min(h,h-dy)
    if x1>x0 and y1>y0:out[y0+dy:y1+dy,x0+dx:x1+dx]=array[y0:y1,x0:x1]
    return out

def stabilize(current,previous,dx,dy,weight=.25):
    import numpy as np
    a=np.asarray(current,dtype=np.float32);b=np.asarray(previous,dtype=np.float32)
    if a.ndim!=2 or a.shape!=b.shape or not np.isfinite(a).all() or not np.isfinite(b).all() or a.min()<0 or a.max()>1 or b.min()<0 or b.max()>1 or not 0<=weight<=.5:raise ValueError("Invalid alpha")
    prior=shift(b,dx,dy)
    # Blend only where aligned predictions agree; preserve newly revealed boundaries.
    return np.where(np.abs(a-prior)<=.25,(1-weight)*a+weight*prior,a).astype(np.float32)

def reconstruct(frames,masks):
    import numpy as np
    if not frames or len(frames)!=len(masks) or len(frames)>12:raise ValueError("Invalid sequence")
    rgb=np.asarray(frames,dtype=np.float32);alpha=np.asarray(masks,dtype=np.float32)
    if rgb.ndim!=4 or rgb.shape[-1]!=3 or alpha.shape!=rgb.shape[:3] or not np.isfinite(rgb).all() or not np.isfinite(alpha).all() or rgb.min()<0 or rgb.max()>255 or alpha.min()<0 or alpha.max()>1:raise ValueError("Invalid observations")
    visible=alpha<=.05
    count=visible.sum(axis=0)
    observed=np.divide((rgb*visible[...,None]).sum(axis=0),np.maximum(count,1)[...,None])
    # Unknown regions stay transparent; no fake reconstruction.
    out=np.zeros((*count.shape,4),dtype=np.uint8)
    out[:,:,:3]=np.uint8(np.clip(observed,0,255));out[:,:,3]=np.where(count>0,255,0)
    return out,{"observed_fraction":round(float((count>0).mean()),6),"unknown_pixels":int((count==0).sum()),"method":"observed_static_background_only","generative_fill":False}

def qualify(model_dir,root):
    import numpy as np
    from PIL import Image
    root=private_root(root);model_dir=Path(model_dir).resolve(strict=True)
    # Inputs are fixed synthetic assets approved for this pilot; no arbitrary queued paths.
    qa=root/"synthetic-character.png";ref=root/"synthetic-reference.png";plate=root/"synthetic-clean-plate.png"
    with Image.open(qa) as f:subject=f.convert("RGB")
    with Image.open(ref) as f:truth=np.asarray(f.convert("L"),dtype=np.float32)/255
    with Image.open(plate) as f:bg=np.asarray(f.convert("RGB"))
    if subject.size!=(640,480) or truth.shape!=(480,640) or bg.shape!=(480,640,3):raise ValueError("Unexpected fixture")
    work=Path(tempfile.mkdtemp(prefix="temporal-",dir=root)); raw=[];smooth=[];images=[];scores=[];prev=None
    for i,dx in enumerate((-64,0,64)):
        t=shift(truth,dx,0); fg=shift(np.asarray(subject),dx,0)
        arr=np.uint8(fg*t[...,None]+bg*(1-t[...,None]))
        im=Image.fromarray(arr); images.append(arr)
        a=np.asarray(subject_alpha(im,model_dir/PINNED_MODELS["ben2"][0],[164+dx,45,480+dx,460]),dtype=np.float32)
        b=a if prev is None else stabilize(a,prev,64,0)
        prev=b;raw.append(a);smooth.append(b)
        refim=Image.fromarray(np.uint8(t*255))
        scores.append({"raw":mask_quality(Image.fromarray(a,mode="F"),refim)["iou"],"stabilized":mask_quality(Image.fromarray(b,mode="F"),refim)["iou"]})
        rgba=im.convert("RGBA");rgba.putalpha(Image.fromarray(np.uint8(np.clip(b,0,1)*255)));rgba.save(work/f"alpha-{i}.png")
        print("TEMPORAL_FRAME",i,scores[-1],flush=True)
    result,coverage=reconstruct(images,smooth)
    Image.fromarray(result,"RGBA").save(work/"background-observed.png")
    known=result[:,:,3]>0
    error=float(np.abs(result[:,:,:3].astype(float)-bg.astype(float))[known].mean())
    drift=lambda seq:float(np.mean([np.abs(seq[i]-shift(seq[i-1],64,0)).mean() for i in (1,2)]))
    report={"passed":min(s["stabilized"] for s in scores)>=.85 and error<5,"frames":3,"iou":scores,"raw_temporal_error":round(drift(raw),6),"stabilized_temporal_error":round(drift(smooth),6),"background":coverage,"observed_pixel_mae":round(error,4),"artifact":work.name,"background_sha256":sha(work/"background-observed.png"),"motion_source":"known_fixture_translation","publication_authorized":False}
    (work/"receipt.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    return report
