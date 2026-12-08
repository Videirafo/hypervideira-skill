"""Private, resumable thirty-second original 3D narrative preview."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from .design_to_motion import require
from .character_profile import DEFAULT,normalize,identity,direction
from .webgl_preview import render_frames
from .design_performance import amplitude_wav
from .design_av import check_wav
from .sound_design import mix
from .media_quality import audit
from .neural_voice import synthesize
from .studio_templates import validate_story

FPS=12
WIDTH=540
HEIGHT=960
SECONDS=5
COUNT=6
FRAMES=FPS*SECONDS*COUNT
SCENES=[
    ("studio","medium","calm","Uma ideia nasce quando olhamos o mundo de outro jeito.","calm","room-bed"),
    ("forest","wide","curious","Na natureza, cada movimento revela um novo detalhe.","neutral","forest-bed"),
    ("city","orbit","confident","A cidade transforma movimento em novas possibilidades.","energetic","city-bed"),
    ("forest","medium","explain","Com luz e som, damos vida a cada descoberta.","neutral","forest-bed"),
    ("studio","close","confident","Uma história é feita de escolhas, ritmo e emoção.","dramatic","room-bed"),
    ("city","wide","calm","E o próximo capítulo começa com a sua imaginação.","calm","city-bed")]

def sha(path):
    with Path(path).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def save(path,data):
    with Path(path).open("x",encoding="utf-8") as f:json.dump(data,f,ensure_ascii=False,indent=2)

def story_plan(profile):
    p=normalize(profile)
    return {"schema":1,"fps":FPS,"width":WIDTH,"height":HEIGHT,"frames":FRAMES,
            "profile":p,"identity_sha256":identity(p),
            "scenes":[{"start":i*60,"end":(i+1)*60,"environment":env,
             "direction":dict(shot=shot,acting=acting),"text":line,"delivery":delivery,"ambience":bed}
             for i,(env,shot,acting,line,delivery,bed) in enumerate(SCENES)]}

def init_job(root,model_plan,profile,piper,custom_plan=None):
    root=Path(root).absolute();require(not root.exists() and root.parent.is_dir(),"new private job required")
    model_plan=Path(model_plan).resolve(strict=True)
    original=json.loads(model_plan.read_text(encoding="utf-8"))
    plan=story_plan(profile) if custom_plan is None else validate_story(custom_plan)
    speech={k:original[k] for k in ("language","model")}
    speech.update(fps=FPS,frames=FRAMES,segments=[
        dict(start=s["start"]+3,end=s["end"]-3,text=s["text"],delivery=s["delivery"]) for s in plan["scenes"]])
    root.mkdir(mode=0o700)
    save(root/"story.json",plan)
    r=synthesize(speech,model_plan.parent,root/"voice.wav",piper)
    save(root/"voice-report.json",r)
    require(check_wav(root/"voice.wav")==30,"narration duration mismatch")
    return r

def load_job(root):
    root=Path(root).resolve(strict=True)
    p=json.loads((root/"story.json").read_text(encoding="utf-8"))
    if p.get("schema")==2:validate_story(p)
    else:require(p==story_plan(p["profile"]),"invalid or modified story plan")
    r=json.loads((root/"voice-report.json").read_text(encoding="utf-8"))
    require(sha(root/"voice.wav")==r["audio_sha256"] and check_wav(root/"voice.wav")==30,"voice digest mismatch")
    return root,p,r

def verify_scene(root,p,r,i,package):
    s=p["scenes"][i];folder=root/f"scene-{i:02d}";path=folder/"report.json"
    b=json.loads(path.read_text())
    expected_package=hashlib.sha256((package/"build/three.module.js").read_bytes()+(package/"build/three.core.js").read_bytes()).hexdigest()
    variant=p.get("stage_variant","classic")
    expected_scene=sha(Path(__file__).with_name("studio_3d_pro.mjs" if variant=="pro" else "studio_3d.mjs"))
    require(b.get("identity_sha256")==p["identity_sha256"] and b.get("direction")==s["direction"]
            and b.get("environment")==s["environment"] and b.get("start_frame")==s["start"]
            and b.get("frames")==60 and b.get("fps")==FPS and b.get("width")==WIDTH and b.get("height")==HEIGHT
            and b.get("stage_variant","classic")==variant and b.get("scene_sha256")==expected_scene and b.get("package_sha256")==expected_package
            and b.get("webgl2") is True and b.get("sandbox_disabled") is False
            and b.get("mouth_mode")=="clean_amplitude" and b.get("publication_authorized") is False
            and len(b.get("frame_sha256",[]))==60,"scene evidence mismatch")
    voice_binding=json.loads((folder/"voice-binding.json").read_text())
    require(voice_binding=={"voice_sha256":r["audio_sha256"],"start":s["start"],"end":s["end"]},"scene voice mismatch")
    for j,d in enumerate(b["frame_sha256"]):
        f=folder/f"{j:06d}.png";require(f.is_file() and not f.is_symlink() and sha(f)==d,"scene frame mismatch")
    return b

def render_scene(root,package,index,sandbox_user=None):
    root,p,r=load_job(root);package=Path(package).resolve(strict=True)
    require(type(index) is int and 0<=index<COUNT,"invalid scene index")
    folder=root/f"scene-{index:02d}"
    if folder.exists():
        verify_scene(root,p,r,index,package);return {"scene":index,"reused":True}
    s=p["scenes"][index]
    envelope=amplitude_wav(root/"voice.wav",FPS,FRAMES)
    report=render_frames(package,folder,WIDTH,HEIGHT,FPS,SECONDS,s["environment"],sandbox_user=sandbox_user,
                         mouth=envelope[s["start"]:s["end"]],start_frame=s["start"],profile=p["profile"],direction=s["direction"],stage_variant=p.get("stage_variant","classic"))
    save(folder/"voice-binding.json",{"voice_sha256":r["audio_sha256"],"start":s["start"],"end":s["end"]})
    verify_scene(root,p,r,index,package)
    return {"scene":index,"reused":False,"frames":report["frames"],"identity_sha256":report["identity_sha256"]}

def stamp(frame):
    ms=round(frame*1000/FPS)
    return f"{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d},{ms%1000:03d}"

def finalize(root,package):
    root,p,r=load_job(root);package=Path(package).resolve(strict=True)
    out=root/"final";require(not out.exists(),"new final directory required")
    ffmpeg=shutil.which("ffmpeg");require(ffmpeg,"FFmpeg required")
    for i in range(COUNT):verify_scene(root,p,r,i,package)
    with tempfile.TemporaryDirectory(dir=root) as temp:
        stage=Path(temp);events=[]
        for i,s in enumerate(p["scenes"]):
            start=s["start"]
            for kind,offset,gain,pan in ((s["ambience"],0,.32,0),("chime",2,.12,-.25),("whoosh",50,.20,.35)):
                events.append(dict(kind=kind,frame=start+offset,gain=gain,pan=pan))
            for j in range(60):
                src=root/f"scene-{i:02d}"/f"{j:06d}.png";dest=stage/f"{start+j:06d}.png";os.link(src,dest)
        mr=mix({"fps":FPS,"frames":FRAMES,"channels":2,"tracks":[dict(role="voice",path="voice.wav",start=0,gain=.73,rights_ok=True,language="pt-BR",listening_approved=False)],"events":events},root,stage/"mix.wav",preview=True)
        result=stage/"video.mp4"
        subprocess.run([ffmpeg,"-nostdin","-v","error","-framerate",str(FPS),"-i",str(stage/"%06d.png"),"-i",str(stage/"mix.wav"),"-map","0:v:0","-map","1:a:0","-c:v","libx264","-threads","2","-pix_fmt","yuv420p","-crf","22","-c:a","aac","-b:a","128k","-t","30","-movflags","+faststart",str(result)],check=True,capture_output=True,timeout=120)
        qa=audit(result,dict(width=WIDTH,height=HEIGHT,fps=FPS,frames=FRAMES,audio=True,motion=True))
        require(qa["technical_pass"] and qa["media"]["audio_channels"]==2,"final QA failed")
        captions="".join(f"{i+1}\n{stamp(t['start'])} --> {stamp(t['end'])}\n{s['text']}\n\n" for i,(t,s) in enumerate(zip(r["segments"],p["scenes"])))
        (stage/"captions.srt").write_text(captions,encoding="utf-8")
        report={"schema":1,"identity_sha256":p["identity_sha256"],"scenes":COUNT,"frames":FRAMES,"voice_sha256":r["audio_sha256"],"quality":qa,"mix":mr,"captions":"measured segment timing, separate SRT","preview_only":True,"publication_authorized":False}
        save(stage/"report.json",report)
        out.mkdir(mode=0o700)
        for name in ("video.mp4","mix.wav","captions.srt","report.json"):os.link(stage/name,out/name)
    return report

def verify_final(root,package):
    root,p,r=load_job(root);package=Path(package).resolve(strict=True)
    for i in range(COUNT):verify_scene(root,p,r,i,package)
    out=root/"final";report=json.loads((out/"report.json").read_text())
    require(report.get("identity_sha256")==p["identity_sha256"] and report.get("voice_sha256")==r["audio_sha256"]
            and report.get("frames")==FRAMES and report.get("scenes")==COUNT
            and report.get("preview_only") is True and report.get("publication_authorized") is False,"final classification mismatch")
    require(sha(out/"mix.wav")==report["mix"]["sha256"],"mix hash mismatch")
    qa=audit(out/"video.mp4",dict(width=WIDTH,height=HEIGHT,fps=FPS,frames=FRAMES,audio=True,motion=True))
    require(qa["technical_pass"] and qa["media"]["audio_channels"]==2 and qa["sha256"]==report["quality"]["sha256"],"final digest mismatch")
    captions="".join(f"{i+1}\n{stamp(t['start'])} --> {stamp(t['end'])}\n{s['text']}\n\n" for i,(t,s) in enumerate(zip(r["segments"],p["scenes"])))
    require((out/"captions.srt").read_text(encoding="utf-8")==captions,"captions mismatch")
    return {"identity_sha256":p["identity_sha256"],"artifact_sha256":qa["sha256"],"scenes":COUNT,
            "frames":FRAMES,"quality":qa["decision"],"preview_only":True,"publication_authorized":False}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("job",type=Path)
    s=p.add_subparsers(dest="action",required=True)
    i=s.add_parser("init");i.add_argument("model_plan",type=Path);i.add_argument("piper",type=Path);i.add_argument("--profile",type=Path)
    b=s.add_parser("scene");b.add_argument("package",type=Path);b.add_argument("index",type=int);b.add_argument("--sandbox-user")
    f=s.add_parser("finalize");f.add_argument("package",type=Path)
    v=s.add_parser("verify");v.add_argument("package",type=Path)
    a=p.parse_args()
    if a.action=="init":r=init_job(a.job,a.model_plan,json.loads(a.profile.read_text()) if a.profile else DEFAULT,a.piper)
    elif a.action=="scene":r=render_scene(a.job,a.package,a.index,a.sandbox_user)
    elif a.action=="finalize":r=finalize(a.job,a.package)
    else:r=verify_final(a.job,a.package)
    print(json.dumps(r,indent=2))
if __name__=="__main__":main()
