"""Prepare private voice, acoustic morphs, soundtrack, captions and delivery."""
import argparse, json, math, subprocess, wave, hashlib, shutil
from pathlib import Path
from .intelligence_lab_v32 import build_plan, validate_plan, sound_plan
from .intelligence_lab_v24 import mouth_track
from .sound_design import mix
from .media_quality import audit
from .intelligence_lab_v16 import sha, write_json, require

def run(args,timeout=120):
    return subprocess.run([str(x) for x in args],capture_output=True,check=True,timeout=timeout)
def prepare(root,model,bank,rhubarb):
    import numpy as np
    import soundfile as sf
    from kokoro_onnx import Kokoro
    root=Path(root).absolute(); require(not root.exists(),"new job folder required")
    root.mkdir(parents=True)
    p=build_plan();write_json(root/"plan.json",p)
    k=Kokoro(str(model),str(bank))
    ff=shutil.which("ffmpeg");require(ff,"FFmpeg required")
    require(Path(rhubarb).name.lower() in ("rhubarb.exe","rhubarb"),"Rhubarb required")
    track=[[0,0,0] for _ in range(180)];receipts=[];subs=[];names=[]
    def stamp(t):
        ms=round(t*1000);return f"{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d},{ms%1000:03d}"
    for s in p["scenes"]:
        i=s["id"];raw=root/f"raw-{i}.wav";name=f"voice-{i}.wav";voice=root/name
        samples,rate=k.create(s["text"],voice=p["voice"],speed=s["speed"],lang="pt-br")
        samples=np.asarray(samples);duration=len(samples)/rate
        require(rate==24000 and 0<duration<=4.65 and np.isfinite(samples).all() and np.max(np.abs(samples))>0,"voice exceeds scene or invalid")
        sf.write(raw,samples,rate,subtype="PCM_16")
        run([ff,"-nostdin","-v","error","-n","-i",raw,"-ar","48000","-ac","1","-c:a","pcm_s16le",voice])
        cue=root/f"cues-{i}.json"
        run([rhubarb,"-r","phonetic","-f","json","-o",cue,voice],60)
        cues=json.loads(cue.read_text(encoding="utf-8"))["mouthCues"]
        frames=mouth_track(cues,duration,12)["frames"]
        for f in frames:
            idx=s["start"]+3+f["frame"]
            require(idx<s["end"],"face track exceeds shot")
            track[idx]=f["morphs"]
        start=(s["start"]+3)/12
        subs.append(f"{i+1}\n{stamp(start)} --> {stamp(start+duration)}\n{s['text']}\n")
        names.append(name);receipts.append({"scene":i,"duration_s":duration,"delivery":s["delivery"],"speed":s["speed"],"voice_sha256":sha(voice),"cues":len(cues),"emotion_review":"PENDING"})
    # Original synthesized musical bed, not a recording or existing song.
    t=np.arange(15*48000,dtype=np.float64)/48000
    music=np.zeros_like(t)
    for i,chord in enumerate(((130.81,164.81,196.0),(146.83,174.61,220.0),(110.,130.81,164.81))):
        mask=(t>=5*i)&(t<5*(i+1));x=t[mask]-5*i
        env=np.minimum(1,x/.4)*np.minimum(1,(5-x)/.6)
        music[mask]=env*sum(np.sin(2*np.pi*f*x)*.035 for f in chord)
    sf.write(root/"original-score.wav",music,48000,subtype="PCM_16")
    ap=sound_plan(p,names)
    ap["tracks"].append({"role":"music","path":"original-score.wav","start":0,"gain":.40,"rights_ok":True,"pan":0})
    r=mix(ap,root,root/"mix.wav",preview=True)
    write_json(root/"voice-report.json",receipts);write_json(root/"face-track.json",track);write_json(root/"mix-report.json",r)
    (root/"captions.srt").write_text("\n".join(subs),encoding="utf-8")
    print(json.dumps({"voices":receipts,"mix":r},ensure_ascii=True),flush=True)
def finish(root):
    root=Path(root).resolve(strict=True);p=validate_plan(json.loads((root/"plan.json").read_text(encoding="utf-8")))
    r=json.loads((root/"frames/render-report.json").read_text(encoding="utf-8"));require(r["frames"]==180 and r["identity_sha256"]==p["identity_sha256"],"render identity mismatch")
    require(len(r["frame_sha256"])==180,"frame count")
    for i,h in enumerate(r["frame_sha256"]):require(sha(root/"frames"/f"{i:06d}.png")==h,"frame digest mismatch")
    ff=shutil.which("ffmpeg");require(ff,"FFmpeg required");out=root/"cinema-v32.mp4"
    run([ff,"-nostdin","-v","error","-n","-framerate","12","-i",root/"frames/%06d.png","-i",root/"mix.wav","-i",root/"captions.srt","-map","0:v:0","-map","1:a:0","-map","2:s:0","-c:v","libx264","-threads","2","-pix_fmt","yuv420p","-c:a","aac","-c:s","mov_text","-metadata:s:s:0","language=por","-t","15","-movflags","+faststart",out])
    q=audit(out,{"width":540,"height":960,"fps":12,"frames":180,"audio":True,"motion":True})
    write_json(root/"quality.json",q);print(json.dumps(q,ensure_ascii=True),flush=True)
    require(q["technical_pass"],"technical QA failed")
def main():
    p=argparse.ArgumentParser();p.add_argument("command",choices=["prepare","finish"]);p.add_argument("root");p.add_argument("--model");p.add_argument("--bank");p.add_argument("--rhubarb");a=p.parse_args()
    if a.command=="prepare":prepare(a.root,a.model,a.bank,a.rhubarb)
    else:finish(a.root)
if __name__=="__main__":main()
