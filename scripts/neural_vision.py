"""Local ONNX matting, relative depth and bounded layered-camera qualification."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import tempfile

from .creative_production import private_root, sha

PINNED_MODELS = {
    "ben2": ("ben2-base.onnx","22cea62108ff53b7ccc20f7a008bf30494228d84b1687f29ecbe76936a998101"),
    "depth": ("depth-small.onnx","afb6a5c28f3b6bf1618c6e43f02073ef9dfdc70e937502d51603e57b0a1df10c"),
}

def session(path, kind):
    import onnxruntime as ort
    expected=PINNED_MODELS[kind][1]
    if path.is_symlink() or not path.is_file() or sha(path)!=expected:
        raise ValueError("Unqualified model bytes")
    options=ort.SessionOptions()
    options.intra_op_num_threads=2
    options.inter_op_num_threads=1
    options.enable_mem_pattern=False
    return ort.InferenceSession(str(path),sess_options=options,providers=["CPUExecutionProvider"])

def normalize(values):
    import numpy as np
    values=np.asarray(values,dtype=np.float32).squeeze()
    if values.ndim!=2 or not np.isfinite(values).all() or float(np.ptp(values))<1e-7:
        raise ValueError("Invalid or constant prediction")
    return (values-values.min())/(values.max()-values.min())

def predict(image, path, kind):
    import numpy as np
    from PIL import Image
    sess=session(path,kind)
    inp=sess.get_inputs()[0]
    shape=inp.shape
    if kind=="ben2":
        w=h=1024
        arr=np.asarray(image.resize((w,h),Image.Resampling.BILINEAR),dtype=np.float32)/255
    else:
        # The pinned ONNX export and DPT processor use multiples of 14.
        h,w=shape[-2:]
        if not isinstance(h,int) or not isinstance(w,int):
            h=w=518
        arr=np.asarray(image.resize((w,h),Image.Resampling.BICUBIC),dtype=np.float32)/255
        arr=(arr-np.array([.485,.456,.406],dtype=np.float32))/np.array([.229,.224,.225],dtype=np.float32)
    data=np.ascontiguousarray(arr.transpose(2,0,1)[None],dtype=np.float32)
    raw=sess.run(None,{inp.name:data})[0]
    mask=normalize(raw)
    return Image.fromarray(mask,mode="F").resize(image.size,Image.Resampling.BILINEAR)

def camera_frame(image, alpha, relative_depth, phase, clean_plate=None):
    """Four depth bands and an isolated foreground with perspective translation.

    This is a layered 2.5D camera, not reconstructed 3D geometry.
    Exposed holes are approximated by a blurred background.
    """
    import numpy as np
    from PIL import Image,ImageFilter
    if not isinstance(phase,(int,float)) or not math.isfinite(phase) or not -1<=phase<=1:
        raise ValueError("Invalid camera phase")
    w,h=image.size
    if alpha.size!=image.size or relative_depth.size!=image.size:
        raise ValueError("Mismatched layers")
    d=np.asarray(relative_depth,dtype=np.float32)
    a=np.asarray(alpha,dtype=np.float32)
    if not np.isfinite(d).all() or not np.isfinite(a).all() or d.min()<0 or d.max()>1 or a.min()<0 or a.max()>1:
        raise ValueError("Invalid layer values")
    if clean_plate is not None and clean_plate.size!=image.size:raise ValueError("Mismatched clean plate")
    result=(clean_plate if clean_plate is not None else image.filter(ImageFilter.GaussianBlur(18))).convert("RGBA")
    src=image.convert("RGBA")
    for i in range(4):
        mask=((d>=i/4)&(d< (i+1)/4 if i<3 else d<=1))*(1-a)
        layer=src.copy()
        layer.putalpha(Image.fromarray(np.uint8(mask*255)))
        z=4-i*.65
        # Pinhole projection for a camera translating across layered planes.
        focal=w*.8; camera_x=phase*.045; camera_z=.035
        dx=focal*camera_x/(z-camera_z)
        scale=z/(z-camera_z)
        layer=layer.resize((round(w*scale),round(h*scale)),Image.Resampling.BICUBIC)
        result.alpha_composite(layer,(round((w-layer.width)/2+dx),round((h-layer.height)/2)))
    subject=src.copy();subject.putalpha(Image.fromarray(np.uint8(a*255)))
    result.alpha_composite(subject,(round(phase*w*.035),0))
    return result.convert("RGB")

def subject_alpha(image,model,roi=None):
    from PIL import Image
    if roi is None:
        return predict(image,model,"ben2")
    if (len(roi)!=4 or any(type(x) is not int for x in roi) or
        not 0<=roi[0]<roi[2]<=image.width or not 0<=roi[1]<roi[3]<=image.height):
        raise ValueError("Invalid operator-selected subject region")
    mask=predict(image.crop(tuple(roi)),model,"ben2")
    full=Image.new("F",image.size,0)
    full.paste(mask,(roi[0],roi[1]))
    return full

def mask_quality(alpha, reference):
    import numpy as np
    if alpha.size!=reference.size:raise ValueError("Mismatched ground truth")
    a=np.asarray(alpha,dtype=np.float32)>.5
    ref=np.asarray(reference.convert("L"))>127
    union=int(np.logical_or(a,ref).sum())
    if union==0:raise ValueError("Empty mask")
    iou=float(np.logical_and(a,ref).sum())/union
    return {"iou":round(iou,4),"reference":"operator_supplied","quality_pass":iou>=.85}

def qualify(source,model_dir,output_dir,reference=None,clean_plate=None,roi=None):
    import numpy as np
    from PIL import Image
    root=private_root(output_dir)
    model_dir=Path(model_dir).resolve(strict=True)
    source=Path(source).resolve(strict=True)
    if source.stat().st_size>15*1024*1024:raise ValueError("Source too large")
    with Image.open(source) as im:
        if im.width*im.height>4_000_000:raise ValueError("Source dimensions exceed budget")
        image=im.convert("RGB")
    work=Path(tempfile.mkdtemp(prefix="neural-",dir=root))
    alpha=subject_alpha(image,model_dir/PINNED_MODELS["ben2"][0],roi)
    a=np.clip(np.asarray(alpha),0,1)
    rgba=image.convert("RGBA");rgba.putalpha(Image.fromarray(np.uint8(a*255)));rgba.save(work/"cutout.png")
    print("BEN2_PASS",flush=True)
    depth=predict(image,model_dir/PINNED_MODELS["depth"][0],"depth")
    d=np.clip(np.asarray(depth),0,1)
    Image.fromarray(np.uint16(d*65535)).save(work/"depth.png")
    print("DEPTH_PASS",flush=True)
    truth=None
    if reference is not None:
        with Image.open(reference) as im:truth=mask_quality(Image.fromarray(a,mode="F"),im.copy())
    plate=None
    if clean_plate is not None:
        with Image.open(clean_plate) as im:plate=im.convert("RGB")
    frames=[]
    for i in range(60):
        frame=camera_frame(image,Image.fromarray(a,mode="F"),Image.fromarray(d,mode="F"),math.sin(i/59*math.tau),plate)
        frame.save(work/("frame%03d.png"%i))
        frames.append(sha(work/("frame%03d.png"%i)))
    subprocess.run(["ffmpeg","-v","error","-n","-framerate","30","-i",str(work/"frame%03d.png"),"-vf","pad=ceil(iw/2)*2:ceil(ih/2)*2","-c:v","libx264","-threads","2","-pix_fmt","yuv420p",str(work/"parallax.mp4")],check=True,timeout=45)
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-count_frames","-show_entries","stream=nb_read_frames","-of","json",str(work/"parallax.mp4")],timeout=20))
    count=int(probe["streams"][0]["nb_read_frames"])
    technical=count==60 and len(set(frames))>10 and .01<float((a>.5).mean())<.99
    report={"technical_pass":technical,"passed":technical and truth is not None and truth["quality_pass"],
        "source_sha256":sha(source),"alpha_sha256":sha(work/"cutout.png"),"depth_sha256":sha(work/"depth.png"),
        "foreground_fraction":round(float((a>.5).mean()),4),"depth_std":round(float(d.std()),4),"frames":count,
        "distinct_frames":len(set(frames)),"render_sha256":sha(work/"parallax.mp4"),
        "artifact_directory":work.name,"depth_type":"relative_monocular","camera":"layered_2.5d",
        "visual_review":"pending","subject_roi":roi,"mask_quality":truth,"clean_plate_used":plate is not None,"publication_authorized":False}
    (work/"receipt.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    return report

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("--model-dir",type=Path,required=True);p.add_argument("--output-dir",type=Path,required=True);p.add_argument("--reference",type=Path);p.add_argument("--clean-plate",type=Path);p.add_argument("--roi",type=int,nargs=4)
    args=p.parse_args(argv)
    result=qualify(args.source,args.model_dir,args.output_dir,args.reference,args.clean_plate,args.roi)
    print(json.dumps(result,indent=2));return int(not result["passed"])

if __name__=="__main__":raise SystemExit(main())
