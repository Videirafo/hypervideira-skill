"""Local Piper adapter with explicit asset approval and measured segment timing."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
import wave

RATE=48000
PRESETS={"neutral":1.0,"calm":1.15,"energetic":.88,"dramatic":1.08}
SHA=re.compile(r"[a-f0-9]{64}")


def require(ok,message):
    if not ok:
        raise ValueError(message)


def integer(x,lo,hi):
    require(type(x) is int and lo<=x<=hi,"invalid integer")
    return x


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def local_asset(root,name,expected,suffix,limit):
    require(isinstance(name,str) and isinstance(expected,str) and SHA.fullmatch(expected),
            "asset and digest required")
    rel=Path(name)
    require(not rel.is_absolute() and not rel.drive and ".." not in rel.parts,"unsafe asset path")
    path=root/rel
    require(path.resolve().is_relative_to(root) and path.is_file()
            and not any((root/Path(*rel.parts[:i])).is_symlink() for i in range(1,len(rel.parts)+1))
            and path.suffix.lower()==suffix and 0<path.stat().st_size<=limit,"invalid asset")
    require(digest(path)==expected,"asset digest mismatch")
    return path


def compile_plan(plan):
    require(isinstance(plan,dict) and plan.get("language")=="pt-BR","PT-BR required")
    fps=integer(plan.get("fps"),12,60)
    frames=integer(plan.get("frames"),1,fps*60)
    segments=plan.get("segments")
    require(isinstance(segments,list) and 1<=len(segments)<=20,"invalid segments")
    lex=plan.get("pronunciation",{})
    require(isinstance(lex,dict) and len(lex)<=50,"invalid pronunciation map")
    def valid_text(s,limit):
        return isinstance(s,str) and 0<len(s.strip())<=limit and all(ord(c)>=32 for c in s)
    require(all(valid_text(k,40) and valid_text(v,80) for k,v in lex.items()),"invalid pronunciation entry")
    pattern=re.compile(r"(?<!\w)(?:"+"|".join(re.escape(k) for k in sorted(lex,key=len,reverse=True))+r")(?!\w)",re.I) if lex else None
    replacements={k.casefold():v for k,v in lex.items()}
    require(len(replacements)==len(lex),"duplicate pronunciation entry")
    out=[];last=0
    for seg in segments:
        require(isinstance(seg,dict) and set(seg)=={"start","end","text","delivery"},"invalid segment")
        start=integer(seg["start"],last,frames-1)
        end=integer(seg["end"],start+1,frames)
        require(valid_text(seg["text"],500),"invalid narration text")
        preset=seg["delivery"]
        require(isinstance(preset,str) and preset in PRESETS,"invalid delivery")
        spoken=pattern.sub(lambda m:replacements[m.group().casefold()],seg["text"]) if pattern else seg["text"]
        require(len(spoken)<=1000,"pronunciation expansion too long")
        out.append(dict(start=start,end=end,text=spoken,length_scale=PRESETS[preset],delivery=preset))
        last=end
    return fps,frames,out


def validate_model(plan,root):
    m=plan.get("model")
    require(isinstance(m,dict) and m.get("engine")=="piper" and m.get("language")=="pt-BR"
            and m.get("rights_ok") is True and m.get("offline_reviewed") is True
            and type(m.get("cost_cents")) is int and m["cost_cents"]==0,
            "approved local zero-cost model required")
    require(isinstance(m.get("version"),str) and bool(m["version"].strip()),"version required")
    model=local_asset(root,m.get("file"),m.get("sha256"),".onnx",512*1024*1024)
    config=local_asset(root,m.get("config"),m.get("config_sha256"),".json",1024*1024)
    require(config.stat().st_size<=1024*1024,"oversized config")
    metadata=json.loads(config.read_text(encoding="utf-8"))
    require(isinstance(metadata,dict) and isinstance(metadata.get("language"),dict)
            and metadata["language"].get("code")=="pt_BR","model config is not PT-BR")
    return model,config


def execute(args,deadline,stdin=None):
    remaining=deadline-time.monotonic()
    require(remaining>0,"voice deadline exceeded")
    subprocess.run(args,input=stdin,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                   check=True,timeout=remaining)


def resolve_piper(executable=None):
    if executable is None:
        return shutil.which("piper")
    path=Path(executable)
    require(path.is_absolute() and path.name.lower() in ("piper","piper.exe")
            and path.is_file() and os.access(path,os.X_OK),"explicit executable Piper path required")
    return str(path.resolve(strict=True))


def synthesize(plan,source_dir,output,piper_executable=None):
    fps,frames,segments=compile_plan(plan)
    root=Path(source_dir).resolve(strict=True)
    output=Path(output).absolute()
    require(output.suffix.lower()==".wav" and output.parent.is_dir()
            and not output.exists() and not output.is_symlink(),"new WAV output required")
    model,config=validate_model(plan,root)
    piper,ffmpeg=resolve_piper(piper_executable),shutil.which("ffmpeg")
    require(piper and ffmpeg,"approved local Piper and FFmpeg installations required")
    deadline=time.monotonic()+120
    n=round(frames*RATE/fps)
    buffer=bytearray(n*2);timing=[]
    with tempfile.TemporaryDirectory(dir=output.parent) as folder:
        tmp=Path(folder)
        for i,seg in enumerate(segments):
            raw=tmp/f"raw-{i}.wav";norm=tmp/f"pcm-{i}.wav"
            execute([piper,"--model",str(model),"--config",str(config),"--output-file",str(raw),
                     "--length-scale",str(seg["length_scale"]),
                     "--noise-scale",str({"neutral":.667,"calm":.52,"energetic":.78,"dramatic":.72}[seg["delivery"]]),
                     "--noise-w-scale",str({"neutral":.8,"calm":.62,"energetic":.90,"dramatic":.87}[seg["delivery"]])],deadline,(seg["text"]+"\n").encode())
            require(raw.is_file() and 0<raw.stat().st_size<=12*1024*1024,"invalid generated WAV")
            execute([ffmpeg,"-nostdin","-v","error","-protocol_whitelist","file,pipe","-i",str(raw),
                     "-map","0:a:0","-ac","1","-ar",str(RATE),"-c:a","pcm_s16le",str(norm)],deadline)
            start,end=(round(seg[k]*RATE/fps) for k in ("start","end"))
            with wave.open(str(norm),"rb") as f:
                count=f.getnframes()
                require(f.getparams()[:3]==(1,2,RATE) and 0<count<=end-start,"narration exceeds assigned slot")
                data=f.readframes(count)
                require(len(data)==count*2 and any(data),"invalid or silent narration")
            buffer[start*2:(start+count)*2]=data
            timing.append(dict(start=seg["start"],end=math.ceil((start+count)*fps/RATE),
                               samples=count,delivery=seg["delivery"],timing="measured_segment_duration"))
        staged=tmp/"voice.wav"
        with wave.open(str(staged),"wb") as f:
            f.setparams((1,2,RATE,0,"NONE","not compressed"));f.writeframes(buffer)
        os.link(staged,output)
    return dict(audio_sha256=digest(output),sample_rate=RATE,frames=frames,
                segments=timing,model_sha256=plan["model"]["sha256"],
                model_version=plan["model"]["version"],listening_approved=False,
                phonemes_aligned=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--piper",type=Path,help="absolute trusted local Piper executable")
    args=parser.parse_args()
    try:
        require(args.plan.stat().st_size<=128*1024,"oversized plan")
        plan=json.loads(args.plan.read_text(encoding="utf-8"))
        print(json.dumps(synthesize(plan,args.plan.parent,args.output,args.piper),indent=2))
    except (OSError,ValueError,TypeError,KeyError,wave.Error,EOFError,subprocess.SubprocessError):
        parser.exit(2,"Voice generation rejected; verify local engine, approved model and timing\n")


if __name__=="__main__":
    main()
