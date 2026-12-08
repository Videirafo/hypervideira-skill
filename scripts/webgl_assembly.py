"""Verify and assemble contiguous WebGL frame batches from reviewed compatible workers."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from .design_to_motion import require,integer
from .media_quality import audit

def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def assemble(batches,output):
    require(isinstance(batches,list) and 1<=len(batches)<=30,"invalid batch list")
    out=Path(output).absolute()
    require(out.suffix.lower()==".mp4" and not out.exists() and not out.is_symlink() and out.parent.is_dir(),"new MP4 required")
    ffmpeg=shutil.which("ffmpeg");require(ffmpeg,"ffmpeg required")
    expected=0;profile=None;receipts=[]
    with tempfile.TemporaryDirectory(dir=out.parent) as folder:
        root=Path(folder)
        from PIL import Image
        for entry in batches:
            src=Path(entry).resolve(strict=True);rp=src/"report.json"
            require(rp.is_file() and not rp.is_symlink() and rp.stat().st_size<=65536,"invalid batch report")
            r=json.loads(rp.read_text())
            require(r.get("webgl2") is True and r.get("sandbox_disabled") is False
                    and r.get("mouth_mode")=="none" and r.get("publication_authorized") is False and r.get("start_frame")==expected,"batch continuity or policy mismatch")
            w=integer(r["width"],160,1920);h=integer(r["height"],160,1920);fps=integer(r["fps"],8,24)
            count=integer(r["frames"],1,fps*6)
            require(w*h<=1920*1080 and w%2==h%2==0 and expected+count<=fps*60,"batch budget")
            key=(w,h,fps,r["scene_sha256"],r["package_sha256"],r["environment"],r.get("identity_sha256"),r.get("direction"))
            require(profile is None or key==profile,"incompatible batch")
            profile=key
            hashes=r["frame_sha256"];require(isinstance(hashes,list) and len(hashes)==count,"invalid hashes")
            for i,expected_sha in enumerate(hashes):
                source=src/f"{i:06d}.png"
                require(source.is_file() and not source.is_symlink() and source.stat().st_size<=w*h*5+65536 and sha(source)==expected_sha,"frame integrity mismatch")
                with Image.open(source) as im:require(im.format=="PNG" and im.size==(w,h),"frame size mismatch")
                dest=root/f"{expected+i:06d}.png";shutil.copyfile(source,dest)
                require(sha(dest)==expected_sha,"frame copy mismatch")
            receipts.append({"start_frame":expected,"frames":count,"report_sha256":sha(rp)})
            expected+=count
        staged=root/"final.mp4"
        subprocess.run([ffmpeg,"-nostdin","-v","error","-framerate",str(fps),"-i",str(root/"%06d.png"),"-an","-c:v","libx264","-threads","2","-pix_fmt","yuv420p","-movflags","+faststart",str(staged)],check=True,capture_output=True,timeout=120)
        qa=audit(staged,dict(width=w,height=h,fps=fps,frames=expected,audio=False,motion=True))
        require(qa["technical_pass"],"assembly QA failure")
        os.link(staged,out)
    return {"frames":expected,"batches":receipts,"quality":qa,"remote_dispatch":False,"publication_authorized":False}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);p.add_argument("batches",type=Path,nargs="+");a=p.parse_args();print(json.dumps(assemble(a.batches,a.output),indent=2))
if __name__=="__main__":main()
