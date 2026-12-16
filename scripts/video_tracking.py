"""Local bounded template tracking, neural matting and explicitly approximate fill."""
import json
from pathlib import Path
import subprocess
import tempfile
from .creative_production import private_root, sha
from .temporal_vision import shift, stabilize, reconstruct
from .neural_vision import subject_alpha, mask_quality, PINNED_MODELS

def track(previous,current,box,radius=32):
    import numpy as np
    a=np.asarray(previous,dtype=np.float32);b=np.asarray(current,dtype=np.float32)
    if a.ndim!=2 or a.shape!=b.shape or not np.isfinite(a).all() or not np.isfinite(b).all() or type(radius) is not int or not 4<=radius<=64:raise ValueError("Invalid tracking input")
    h,w=a.shape
    if len(box)!=4 or any(type(x) is not int for x in box):raise ValueError("Invalid tracking region")
    x0,y0,x1,y1=box
    if not 0<=x0<x1<=w or not 0<=y0<y1<=h or min(x1-x0,y1-y0)<16:raise ValueError("Invalid tracking region")
    template=a[y0:y1:2,x0:x1:2];template=template-template.mean();norm=float(np.linalg.norm(template))
    if norm<1e-5:raise ValueError("Untextured tracking region")
    scores=[]
    for dy in range(-radius,radius+1,2):
        for dx in range(-radius,radius+1,2):
            if x0+dx<0 or y0+dy<0 or x1+dx>w or y1+dy>h:continue
            p=b[y0+dy:y1+dy:2,x0+dx:x1+dx:2];p=p-p.mean()
            score=float((p*template).sum()/max(1e-8,float(np.linalg.norm(p))*norm))
            scores.append((score,dx,dy))
    if not scores:raise ValueError("No tracking candidates")
    scores.sort(reverse=True);score,dx,dy=scores[0]
    alternative=max((s for s,x,y in scores if abs(x-dx)+abs(y-dy)>=8),default=-1)
    if score<.85 or score-alternative<.01:raise ValueError("Uncertain or ambiguous tracking")
    return {"dx":dx,"dy":dy,"score":round(score,5),"margin":round(score-alternative,5)}

def fill_unknown(rgba,max_steps=128):
    import numpy as np
    a=np.asarray(rgba)
    if a.ndim!=3 or a.shape[2]!=4 or a.dtype!=np.uint8 or not 1<=max_steps<=256:raise ValueError("Invalid fill input")
    known=a[:,:,3]==255
    if not known.any():raise ValueError("No observed pixels")
    rgb=a[:,:,:3].astype(np.float32);available=known.copy()
    for _ in range(max_steps):
        if available.all():break
        total=np.zeros_like(rgb);count=np.zeros(known.shape,np.float32)
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
            valid=shift(available,dx,dy)
            total+=shift(rgb,dx,dy)*valid[...,None];count+=valid
        new=(~available)&(count>0)
        if not new.any():break
        rgb[new]=total[new]/count[new,None];available|=new
    provenance=np.where(known,255,np.where(available,128,0)).astype(np.uint8)
    result=np.dstack([np.uint8(np.clip(np.round(rgb),0,255)),np.where(available,255,0).astype(np.uint8)])
    return result,provenance

def qualify(root,model_dir):
    import numpy as np
    from PIL import Image
    root=private_root(root);model_dir=Path(model_dir).resolve(strict=True)
    work=Path(tempfile.mkdtemp(prefix="tracking-",dir=root))
    with Image.open(root/"synthetic-character.png") as f:fg=np.asarray(f.convert("RGB"))
    with Image.open(root/"synthetic-reference.png") as f:truth=np.asarray(f.convert("L"),dtype=np.float32)/255
    with Image.open(root/"synthetic-clean-plate.png") as f:bg=np.asarray(f.convert("RGB"))
    if fg.shape!=(480,640,3) or bg.shape!=fg.shape or truth.shape!=fg.shape[:2]:raise ValueError("Invalid fixture dimensions")
    moves=[(0,0),(24,8),(48,16)]
    for i,(dx,dy) in enumerate(moves):
        m=shift(truth,dx,dy);arr=np.uint8(shift(fg,dx,dy)*m[...,None]+bg*(1-m[...,None]))
        Image.fromarray(arr).save(work/f"source-{i:03}.png")
    video=work/"fixture.mp4"
    subprocess.run(["ffmpeg","-v","error","-n","-framerate","1","-i",str(work/"source-%03d.png"),"-c:v","libx264","-threads","2","-pix_fmt","yuv420p",str(video)],check=True,timeout=30)
    raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(video),"-f","rawvideo","-pix_fmt","rgb24","-"],timeout=20)
    frames=np.frombuffer(raw,dtype=np.uint8).reshape((-1,480,640,3))
    if len(frames)!=3:raise ValueError("Unexpected video frame count")
    roi=[164,45,480,460];box=[275,75,365,175];prev=None;oldgray=None;alphas=[];scores=[];tracks=[]
    for i,arr in enumerate(frames):
        gray=arr.astype(np.float32).mean(axis=2)
        dx=dy=0
        if oldgray is not None:
            t=track(oldgray,gray,box);tracks.append(t);dx,dy=t["dx"],t["dy"]
            roi=[roi[0]+dx,roi[1]+dy,roi[2]+dx,roi[3]+dy]
            box=[box[0]+dx,box[1]+dy,box[2]+dx,box[3]+dy]
        im=Image.fromarray(arr);a=np.asarray(subject_alpha(im,model_dir/PINNED_MODELS["ben2"][0],roi),dtype=np.float32)
        b=a if prev is None else stabilize(a,prev,dx,dy);prev=b;oldgray=gray;alphas.append(b)
        ref=Image.fromarray(np.uint8(shift(truth,*moves[i])*255))
        scores.append(mask_quality(Image.fromarray(b,mode="F"),ref)["iou"])
        rgba=im.convert("RGBA");rgba.putalpha(Image.fromarray(np.uint8(np.clip(b,0,1)*255)));rgba.save(work/f"alpha-{i}.png")
        print("TRACK_FRAME",i,"iou",scores[-1],"tracks",tracks[-1:] if tracks else [],flush=True)
    observed,coverage=reconstruct(list(frames),alphas);filled,provenance=fill_unknown(observed)
    Image.fromarray(observed,"RGBA").save(work/"observed.png");Image.fromarray(filled,"RGBA").save(work/"filled.png");Image.fromarray(provenance,"L").save(work/"provenance.png")
    unknown=provenance==128
    report={"passed":min(scores)>=.85 and len(tracks)==2 and all(t["dx"]==24 and t["dy"]==8 for t in tracks),"frames":len(frames),"iou":scores,"tracks":tracks,"observed":coverage,"filled_fraction":round(float(unknown.mean()),6),"unknown_remaining":int((provenance==0).sum()),"estimated_region_mae":round(float(np.abs(filled[:,:,:3].astype(float)-bg)[unknown].mean()),3) if unknown.any() else None,"estimated_background_not_observed":True,"video_sha256":sha(video),"provenance_sha256":sha(work/"provenance.png"),"artifact":work.name,"human_review_required":True,"publication_authorized":False}
    (work/"receipt.json").write_text(json.dumps(report,indent=2),encoding="utf-8");return report
