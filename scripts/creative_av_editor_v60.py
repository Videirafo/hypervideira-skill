"""Render an authorized local AV editor project; independent from active production."""
import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
from .creative_editor_bridge_v50 import compile_editor
from .creative_neural_v60 import sha
from .design_to_motion import require
from .media_quality import audit
from .sound_design import mix

def local_asset(root,name,registry):
    require(isinstance(name,str) and name not in ("",".","..") and Path(name).name==name and chr(92) not in name and ":" not in name,"invalid name")
    entry=registry.get(name);require(isinstance(entry,dict) and entry.get("rights") in ("original","licensed"),"reviewed rights required")
    path=root/name
    require(path.is_file() and not path.is_symlink() and sha(path)==entry.get("sha256"),"asset integrity failure")
    return path

def compile_project(project,registry,root):
    root=Path(root).resolve(strict=True)
    require(isinstance(project,dict) and project.get("schema")=="creative-av-editor/1" and project.get("fps")==12,"invalid editor schema")
    require(isinstance(registry,dict),"registry required")
    v=project.get("video");require(isinstance(v,dict),"video required")
    src=local_asset(root,v.get("name"),registry)
    a,b=v.get("inFrame"),v.get("outFrame")
    require(type(a) is int and type(b) is int and 0<=a<b<=720 and b-a<=720,"invalid video interval")
    plan=compile_editor(project.get("audio"),registry,root,math.ceil((b-a)/12))
    require(all(t["start"]<b-a for t in plan["tracks"]),"audio outside interval")
    import wave
    for t in plan["tracks"]:
        with wave.open(str(root/t["path"]),"rb") as f:
            require(t["start"]*4000+f.getnframes()<=(b-a)*4000,"audio clip exceeds selected video interval")
    plan["frames"]=b-a
    return src,a,b,plan

def render(project,registry,root,output):
    root=Path(root).resolve(strict=True);output=Path(output).absolute()
    require(not output.exists() and output.parent.is_dir(),"new output required")
    src,a,b,plan=compile_project(project,registry,root)
    ff=shutil.which("ffmpeg");fp=shutil.which("ffprobe");require(ff and fp,"ffmpeg required")
    info=json.loads(subprocess.check_output([fp,"-v","error","-select_streams","v:0","-show_streams","-of","json",str(src)],timeout=30))["streams"][0]
    require(info["avg_frame_rate"]=="12/1" and int(info.get("nb_frames",0))>=b,"source must be CFR 12fps with sufficient frames")
    w,h=int(info["width"]),int(info["height"])
    require(0<w<=1920 and 0<h<=1920 and w*h<=2073600,"resolution exceeds budget")
    with tempfile.TemporaryDirectory(dir=output.parent) as d:
        d=Path(d);report=mix(plan,root,d/"mix.wav",preview=True)
        cmd=[ff,"-nostdin","-v","error","-threads","2","-i",str(src),"-i",str(d/"mix.wav"),"-filter_complex",f"[0:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS[v]","-map","[v]","-map","1:a:0","-c:v","libx264","-threads","2","-preset","veryfast","-pix_fmt","yuv420p","-c:a","aac","-movflags","+faststart",str(d/"video.mp4")]
        subprocess.run(cmd,check=True,timeout=120)
        qa=audit(d/"video.mp4",dict(width=w,height=h,fps=12,frames=b-a,audio=True,motion=False))
        require(qa["technical_pass"],"technical QA failed")
        output.mkdir();shutil.copyfile(d/"video.mp4",output/"video.mp4");shutil.copyfile(d/"mix.wav",output/"mix.wav")
        result=dict(quality=qa,mix=report,source_sha256=sha(src),inFrame=a,outFrame=b,publication_authorized=False)
        (output/"report.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    return result

def main():
    a=argparse.ArgumentParser();a.add_argument("project",type=Path);a.add_argument("registry",type=Path);a.add_argument("root",type=Path);a.add_argument("output",type=Path);x=a.parse_args()
    print(json.dumps(render(json.loads(x.project.read_text()),json.loads(x.registry.read_text()),x.root,x.output)))
if __name__=="__main__":main()
