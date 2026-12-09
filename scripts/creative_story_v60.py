"""Resumable V50 short: neural dialogue, synthesis visemes, segmented WebGL2."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import wave
from .creative_neural_v60 import MODELS, sha
from .creative_editing_v20 import music
from .sound_design import mix
from .webgl_preview_v60 import render_frames
from .media_quality import audit
from .design_to_motion import require
FPS=12
PROSODY=["reflective","neutral","energetic","calm","reflective","energetic"]
SCENES=[
 ("faber","Como uma ideia se transforma em uma história?","studio","wide"),
 ("jeff","Primeiro, escolha o que você quer transmitir.","studio","medium"),
 ("faber","Depois, dê ritmo aos gestos e às mudanças de cena.","forest","wide"),
 ("cadu","O som ajuda a destacar cada movimento.","forest","orbit"),
 ("faber","E as cores despertam emoções.","city","wide"),
 ("jeff","Agora temos uma história que ganha vida.","city","orbit"),
]
def save(p,x):
    with p.open("x",encoding="utf-8") as f:json.dump(x,f,ensure_ascii=False,indent=2)
def run(args,timeout=120):
    subprocess.run(list(map(str,args)),check=True,stdin=subprocess.DEVNULL,capture_output=True,timeout=timeout)
def read(p):return json.loads(p.read_text(encoding="utf-8"))
def version():
    root=Path(__file__).parent
    files=["creative_story_v60.py","creative_neural_v60.py","studio_dual_v60.mjs","studio_3d_pro.mjs","webgl_preview_v60.py","sound_design.py"]
    return {f:sha(root/f) for f in files}
def init(root,models,python,width=1080,height=1920):
    root=Path(root).absolute();require(not root.exists() and root.parent.is_dir(),"new job required")
    require((width,height) in ((360,640),(1080,1920)),"unsupported size")
    root.mkdir(mode=0o700)
    save(root/"job.json",dict(schema=1,fps=FPS,width=width,height=height,scenes=SCENES,engine=version(),publication_authorized=False))
    for i,(name,text,_,_) in enumerate(SCENES):
        p=root/f"speech-{i}.wav"
        run([python,"-B","-m","scripts.creative_neural_v60",models,name,text,p,"--preset",PROSODY[i]],60)
        r=read(p.with_suffix(".json"))
        require(r["audio_sha256"]==sha(p) and r["duration"]<=5,"invalid speech duration")
    print("VOICE_SCENES_READY",len(SCENES))
def load(root):
    root=Path(root).resolve(strict=True);p=read(root/"job.json")
    require(p["engine"]==version() and p["scenes"]==[list(s) for s in SCENES],"job revision mismatch")
    return root,p
def sample_visemes(report,frames):
    rate=report["rate"];a=report["phonemes"]
    require(a and a[0]["start_sample"]==0 and a[-1]["end_sample"]==report["samples"],"alignment coverage invalid")
    require(all(x["end_sample"]>x["start_sample"] for x in a) and all(x["end_sample"]==y["start_sample"] for x,y in zip(a,a[1:])),"alignment gap")
    return [next((x["viseme"] for x in a if x["start_sample"]<=int((f+.5)*rate/FPS)<x["end_sample"]),"closed") for f in frames]
def render_scene(root,package,i,user,only=None):
    root,p=load(root);require(type(i) is int and 0<=i<len(SCENES),"invalid scene")
    name,text,env,shot=SCENES[i];voice=root/f"speech-{i}.wav";r=read(voice.with_suffix(".json"))
    require(r["audio_sha256"]==sha(voice) and r["model_sha256"]==MODELS[name][0],"speech integrity")
    folder=root/f"scene-{i}";folder.mkdir(exist_ok=True)
    # Smaller independent full-HD batches; preview scenes fit one batch.
    step=2 if p["width"]==1080 else 5
    require(only is None or only in range(0,5,step),"invalid segment")
    for j in range(0,5,step):
        if only is not None and j!=only:continue
        dest=folder/f"part-{j}";count=min(step,5-j)*FPS
        vis=sample_visemes(r,range(j*FPS,j*FPS+count))
        binding=dict(audio_sha256=sha(voice),visemes=vis,environment=env,shot=shot,engine=version(),start=i*60+j*FPS)
        if dest.exists():
            evidence=read(dest/"report.json");require(read(dest/"binding.json")==binding,"binding mismatch")
            require(evidence["width"]==p["width"] and evidence["height"]==p["height"] and evidence["frames"]==count and evidence["mouth_mode"]=="synthesis_visemes","segment mismatch")
            for k,h in enumerate(evidence["frame_sha256"]):require(sha(dest/f"{k:06d}.png")==h,"frame digest mismatch")
        else:
            evidence=render_frames(package,dest,p["width"],p["height"],FPS,count//FPS,env,sandbox_user=user,start_frame=i*60+j*FPS,stage_variant="dual-v60",direction={"shot":shot,"acting":"explain"},visemes=vis)
            save(dest/"binding.json",binding)
        print("SCENE_SEGMENT_PASS",i,j,count,flush=True)
def finalize(root):
    root,p=load(root);out=root/"final";require(not out.exists(),"already finalized")
    ff=shutil.which("ffmpeg");require(ff,"ffmpeg missing")
    import tempfile
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        stage=Path(tmp);sequence=stage/"sequence";sequence.mkdir();tracks=[];events=[];cursor=0
        for i,(name,text,env,shot) in enumerate(SCENES):
            voice=root/f"speech-{i}.wav";r=read(voice.with_suffix(".json"))
            require(r["audio_sha256"]==sha(voice) and r["duration"]<=5,"speech digest/duration")
            wav=stage/f"voice-{i}.wav";run([ff,"-nostdin","-v","error","-i",voice,"-ac","1","-ar","48000","-c:a","pcm_s16le",wav])
            tracks.append(dict(role="voice",path=wav.name,start=i*60,gain=.8,rights_ok=True,language="pt-BR",listening_approved=False))
            events.append(dict(kind="chime",frame=i*60,gain=.12,pan=-.3 if i%2==0 else .3))
            parts=sorted((root/f"scene-{i}").glob("part-*"));require(len(parts)==(3 if p["width"]==1080 else 1),"incomplete scene")
            n=0
            for part in parts:
                e=read(part/"report.json");b=read(part/"binding.json")
                require(b["audio_sha256"]==sha(voice) and b["engine"]==version() and b["start"]==i*60+n and b["visemes"]==sample_visemes(r,range(n,n+e["frames"])) and e["mouth_mode"]=="synthesis_visemes" and e["webgl2"] is True and not e["sandbox_disabled"] and e["width"]==p["width"] and e["height"]==p["height"] and e["fps"]==FPS,"scene evidence mismatch")
                require(len(e["frame_sha256"])==e["frames"],"frame count mismatch")
                for k,h in enumerate(e["frame_sha256"]):
                    src=part/f"{k:06d}.png";require(sha(src)==h,"frame mismatch");shutil.copyfile(src,sequence/f"{cursor:06d}.png");cursor+=1;n+=1
            require(n==60,"scene duration mismatch")
        require(cursor==360,"incomplete film")
        music(stage/"music.wav",30);tracks.append(dict(role="music",path="music.wav",start=0,gain=.46,rights_ok=True))
        m=mix(dict(fps=FPS,frames=360,tracks=tracks,events=events,channels=2),stage,stage/"mix.wav",preview=True)
        target=stage/"video.mp4";run([ff,"-nostdin","-v","error","-framerate",str(FPS),"-i",sequence/"%06d.png","-i",stage/"mix.wav","-map","0:v:0","-map","1:a:0","-c:v","libx264","-threads","2","-preset","veryfast","-pix_fmt","yuv420p","-c:a","aac","-movflags","+faststart",target])
        qa=audit(target,dict(width=p["width"],height=p["height"],fps=FPS,frames=360,audio=True,motion=True))
        require(qa["technical_pass"],"QA failed")
        out.mkdir();shutil.copyfile(target,out/"video.mp4");shutil.copyfile(stage/"mix.wav",out/"mix.wav")
        for i in range(6):shutil.copyfile(sequence/f"{i*60+24:06d}.png",out/f"frame-{i}.png")
        save(out/"report.json",dict(quality=qa,mix=m,scenes=6,voices=sorted(set(s[0] for s in SCENES)),native_full_hd=p["width"]==1080,phoneme_source="Piper synthesis alignment",remote_execution=False,artistic_review=False,publication_authorized=False))
        print(json.dumps(qa))
if __name__=="__main__":
    a=argparse.ArgumentParser();sub=a.add_subparsers(dest="action",required=True)
    x=sub.add_parser("init");x.add_argument("root");x.add_argument("models");x.add_argument("python")
    x=sub.add_parser("scene");x.add_argument("root");x.add_argument("package");x.add_argument("index",type=int);x.add_argument("--sandbox-user",default="nobody");x.add_argument("--part",type=int)
    x=sub.add_parser("finalize");x.add_argument("root")
    z=a.parse_args()
    if z.action=="init":init(z.root,z.models,z.python)
    elif z.action=="scene":render_scene(z.root,z.package,z.index,z.sandbox_user,z.part)
    else:finalize(z.root)