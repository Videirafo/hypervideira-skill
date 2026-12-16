"""Explicit evidence review and capability-based distributed planning."""
import json
import math
import struct
import subprocess
from .creative_production import private_root, sha

NEEDS={"temporal-matting":{"onnxruntime","ben2"},"depth-mesh":{"numpy","pillow"},"kinetic-captions":{"ffmpeg","libass"},"native-3d":{"remotion","webgl2"}}
def choose_worker(task,workers):
    if task not in NEEDS or not isinstance(workers,list) or len(workers)>32:raise ValueError("Invalid distribution request")
    candidates=[]
    for w in workers:
        if not isinstance(w,dict) or not isinstance(w.get("id"),str) or not isinstance(w.get("capabilities"),list):raise ValueError("Invalid worker")
        ram=w.get("available_ram_gib");swap=w.get("swap_used_ratio");disk=w.get("disk_gib")
        if any(type(x) not in (int,float) or not math.isfinite(x) or x<0 for x in (ram,swap,disk)):continue
        if w.get("online") is not True or w.get("probe_verified") is not True or w.get("render_authorized") is not True:continue
        if not NEEDS[task]<=set(w["capabilities"]) or ram<2 or disk<2:continue
        if task=="native-3d" and (ram<5 or swap>=.75 or disk<10):continue
        candidates.append((ram,w["id"]))
    candidates.sort(key=lambda x:(-x[0],x[1]))
    return {"decision":"ELIGIBLE" if candidates else "BLOCKED","worker":candidates[0][1] if candidates else None,"task":task,"dispatch_performed":False}

def review(root):
    root=private_root(root)
    # Explicitly named private receipt groups from this pilot. Never trust paths from receipts.
    checks=[]
    for prefix,file,field in (("temporal-","background-observed.png","background_sha256"),("geometry-","mesh.glb","mesh_sha256"),("kinetic-","final.mp4","sha256")):
        entries=sorted(p for p in root.glob(prefix+"*") if p.is_dir() and not p.is_symlink())
        if len(entries)>16:raise ValueError("Too many attempts; curate private evidence")
        group=[]
        for p in entries:
            receipt=p/"receipt.json";artifact=p/file
            if receipt.is_symlink() or artifact.is_symlink() or not receipt.is_file() or receipt.stat().st_size>65536 or not artifact.is_file():continue
            d=json.loads(receipt.read_text(encoding="utf-8"))
            integrity=sha(artifact)==d.get(field)
            technical=False
            if integrity and prefix=="temporal-":
                from PIL import Image
                with Image.open(artifact) as im:
                    technical=im.mode=="RGBA" and im.size==(640,480) and im.getchannel("A").getextrema()==(0,255)
                technical=technical and len(d.get("iou",[]))==3 and min(x["stabilized"] for x in d["iou"])>=.85 and d["observed_pixel_mae"]<5
            elif integrity and prefix=="geometry-":
                with artifact.open("rb") as f:header=f.read(12)
                technical=len(header)==12 and struct.unpack("<4sII",header)==(b"glTF",2,artifact.stat().st_size) and d["vertices"]>0 and d["triangles"]>0
            elif integrity and prefix=="kinetic-":
                raw=subprocess.check_output(["ffprobe","-v","error","-count_frames","-show_entries","stream=codec_type,width,height,nb_read_frames","-of","json",str(artifact)],timeout=30)
                streams=json.loads(raw)["streams"]
                technical=any(x.get("width")==1080 and x.get("height")==1920 and x.get("nb_read_frames")=="450" for x in streams) and any(x["codec_type"]=="audio" for x in streams) and d.get("previous_caption_layer_present") is False
            group.append({"artifact":p.name,"integrity":integrity,"technical_check":technical,"reported_pass":d.get("passed") is True})
        checks.append({"kind":prefix.rstrip("-"),"attempts":group,"has_valid_attempt":any(x["integrity"] and x["technical_check"] and x["reported_pass"] for x in group)})
    return {"passed":all(x["has_valid_attempt"] for x in checks),"checks":checks,"scope":"local_receipt_and_bounded_artifact_checks","human_visual_audio_review_required":True,"neural_lipsync_verified":False,"production_release":False}
