"""V11–V20: bounded local media conform, mixed soundtrack and graded composite."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
import wave
from array import array

from .editorial_plan import validate, require
from .editorial_render import render, local_media
from .sound_design import mix, RATE
from .neural_voice import compile_plan, synthesize
from .media_quality import audit

def sha(path):
    with Path(path).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def run(args):
    return subprocess.run(args,stdin=subprocess.DEVNULL,capture_output=True,check=True,timeout=120).stdout

def write_wave(path,data):
    with wave.open(str(path),"wb") as w:
        w.setparams((1,2,RATE,0,"NONE","not compressed"))
        w.writeframes(data)

def music(path,seconds):
    """Original procedural ambient chord bed with continuous envelope."""
    tones=(130.8128,164.8138,195.9977,261.6256)
    n=round(seconds*RATE)
    data=array("h")
    for i in range(n):
        t=i/RATE
        env=min(1,t/.6,(seconds-t)/.8)
        signal=sum(math.sin(2*math.pi*f*t)*(.75+.25*math.sin(2*math.pi*.22*t+j)) for j,f in enumerate(tones))/4
        data.append(round(32767*.13*max(0,env)*signal))
    import sys
    if sys.byteorder!="little":data.byteswap()
    write_wave(path,data.tobytes())

def split_dialogue(plan,boundary,delta,kind):
    """Conform adjacent dialogue clips, preserving the second clip source sync."""
    require(type(boundary) is int and type(delta) is int and delta>0 and kind in ("J","L"),"invalid cut")
    import copy
    p=copy.deepcopy(plan)
    left=[c for c in p["dialogue"] if c["end"]==boundary]
    right=[c for c in p["dialogue"] if c["start"]==boundary]
    require(len(left)==len(right)==1,"one adjacent pair required")
    a,b=left[0],right[0]
    shift=-delta if kind=="J" else delta
    a["end"]+=shift;b["start"]+=shift;b["sourceStart"]+=shift
    validate(p)
    return p

def voice_plan(fps,frames,segments):
    """Existing neural engine contract, no synthesis or alignment claims."""
    p={"language":"pt-BR","fps":fps,"frames":frames,"segments":segments}
    compile_plan(p)
    return p

def speaker_visemes(plan,phonemes):
    """Validate authored per-speaker phonemes inside actual timeline cues."""
    from .design_performance import validate_phonemes
    validate(plan)
    require(isinstance(phonemes,dict),"expected speaker tracks")
    speakers={c["speaker"] for c in plan.get("dialogue",[])}
    require(set(phonemes)<=speakers,"unknown speaker")
    return {s:validate_phonemes(cues,[c for c in plan["dialogue"] if c["speaker"]==s],plan["durationFrames"]) for s,cues in phonemes.items()}

def checked_assets(plan,root):
    result={}
    for asset in plan["assets"]:
        require(asset.get("rights") in ("original","licensed"),"reviewed rights required")
        path=local_media(root,asset["path"],asset["kind"])
        require(sha(path)==asset.get("sha256"),"asset digest mismatch")
        result[asset["id"]]=path
    return result

def produce(plan,root,output,full_hd=False):
    meta=validate(plan);root=Path(root).resolve(strict=True);out=Path(output).absolute()
    require(not out.exists() and out.parent.is_dir(),"new output directory required")
    fps=meta["fps"];frames=meta["frames"];duration=frames/fps
    require(12<=fps<=30 and 0<duration<=30 and len(plan.get("dialogue",[]))<=10,"local resource budget exceeded")
    assets=checked_assets(plan,root)
    ff=shutil.which("ffmpeg")
    require(ff,"ffmpeg required")
    base=[ff,"-nostdin","-v","error","-threads","2","-filter_threads","2","-filter_complex_threads","2"]
    from PIL import Image, ImageDraw
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        stage=Path(temp)
        rendered=render(plan,root,stage/"cut.mp4")
        tracks=[]
        for i,c in enumerate(sorted(plan.get("dialogue",[]),key=lambda c:c["start"])):
            # Independent timeline voice clips, with exact source handles and sample counts.
            a=round(c["sourceStart"]*RATE/fps);n=round(c["end"]*RATE/fps)-round(c["start"]*RATE/fps)
            data=run(base+["-protocol_whitelist","file,pipe","-i",str(assets[c["asset"]]),"-map","0:a:0","-vn","-af",f"aresample={RATE},atrim=start_sample={a}:end_sample={a+n},asetpts=PTS-STARTPTS","-ac","1","-ar",str(RATE),"-f","s16le","pipe:1"])
            require(len(data)==n*2,"short audio cue")
            name=f"cue-{i}.wav";write_wave(stage/name,data)
            tracks.append(dict(role="voice",path=name,start=c["start"],gain=.65,rights_ok=True,language="pt-BR",listening_approved=False))
        music(stage/"music.wav",duration)
        tracks.append(dict(role="music",path="music.wav",start=0,gain=.48,rights_ok=True))
        events=[dict(kind="chime",frame=c["start"],gain=.22,pan=-.3 if i%2 else .3) for i,c in enumerate(plan["videoCuts"]) if c["start"]+math.ceil(.7*fps)<=frames]
        mixed=mix(dict(fps=fps,frames=frames,tracks=tracks,events=events,channels=2),stage,stage/"mix.wav",preview=True)
        w,h=(1080,1920) if full_hd else (plan["width"],plan["height"])
        require(w>0 and h>0,"invalid canvas")
        # Original alpha mask / insert: rounded shape, transparent outside, no arbitrary filter expressions.
        tile=Image.new("RGBA",(max(32,w//5),max(32,h//12)))
        d=ImageDraw.Draw(tile);d.rounded_rectangle((1,1,tile.width-2,tile.height-2),radius=tile.height//4,fill=(17,38,56,205),outline=(104,213,205,255),width=max(1,w//180))
        d.line((tile.width//4,tile.height//2,tile.width*3//4,tile.height//2),fill=(104,213,205,255),width=max(2,w//120))
        tile.save(stage/"insert.png")
        vf=f"[0:v]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,eq=contrast=1.04:saturation=1.08:brightness=0.01[v];[v][1:v]overlay={w-tile.width-w//12}:{h//10}:enable='between(t,2,5)'[out]"
        target=stage/"video.mp4"
        run(base+["-i",str(stage/"cut.mp4"),"-i",str(stage/"insert.png"),"-i",str(stage/"mix.wav"),"-filter_complex",vf,"-map","[out]","-map","2:a:0","-frames:v",str(frames),"-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p","-threads","2","-c:a","aac","-b:a","128k","-movflags","+faststart",str(target)])
        quality=audit(target,dict(width=w,height=h,fps=fps,frames=frames,audio=True,motion=True))
        require(quality["technical_pass"],"technical QA failed")
        report={"schema":1,"source_sha256":{k:sha(v) for k,v in assets.items()},"cut":rendered,"mix":mixed,"quality":quality,"speaker_ids":sorted({c["speaker"] for c in plan.get("dialogue",[])}),"speech_verified":False,"phonemes_aligned":False,"native_full_hd":False,"compute_lab_verified":False,"preview_only":True,"publication_authorized":False}
        (stage/"report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
        (stage/"plan.json").write_text(json.dumps(plan,indent=2),encoding="utf-8")
        out.mkdir()
        for f in ("video.mp4","mix.wav","report.json","plan.json"):shutil.copyfile(stage/f,out/f)
    return report

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("plan",type=Path);a.add_argument("output",type=Path);a.add_argument("--full-hd",action="store_true")
    x=a.parse_args()
    require(x.plan.stat().st_size<=2*1024*1024,"plan too large")
    print(json.dumps(produce(json.loads(x.plan.read_text()),x.plan.parent,x.output,x.full_hd)))
if __name__=="__main__":main()