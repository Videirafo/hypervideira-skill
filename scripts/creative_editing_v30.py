"""V21–V30: original two-character 2D dialogue, native raster, offline speech fallback."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
import wave

from PIL import Image, ImageDraw, ImageFont
from .design_performance import amplitude_wav
from .sound_design import mix, EFFECTS
from .creative_editing_v20 import music
from .media_quality import audit

FPS=12
FRAMES=360
W,H=1080,1920
VOICES={"ana":{"engine":"espeak-ng","voice":"pt-br+f3","label":"feminina sintética"},"leo":{"engine":"espeak-ng","voice":"pt-br+m3","label":"masculina sintética"}}
LINES=[
    ("ana","Como transformar uma ideia em uma história?",0,60),
    ("leo","Primeiro, escolha o que quer transmitir.",60,120),
    ("ana","Depois, dê ritmo aos gestos e aos cortes.",120,180),
    ("leo","Use o som para destacar cada movimento.",180,240),
    ("ana","E as cores ajudam a transmitir emoção.",240,300),
    ("leo","Pronto. Agora temos uma história com vida.",300,360),
]
def require(ok,msg):
    if not ok:raise ValueError(msg)
def run(args):
    return subprocess.run(args,stdin=subprocess.DEVNULL,capture_output=True,check=True,timeout=120).stdout
def foley_catalog():
    return [{"id":k,"seconds":v,"source":"original procedural synthesis"} for k,v in sorted(EFFECTS.items())]

def lut_cube():
    # Mild warm grade, 17^3 samples; RGB input/output in [0,1].
    rows=['TITLE "Videira Warm"','LUT_3D_SIZE 17','DOMAIN_MIN 0.0 0.0 0.0','DOMAIN_MAX 1.0 1.0 1.0']
    for b in range(17):
        for g in range(17):
            for r in range(17):
                values=[max(0,min(1,(v/16-.5)*1.06+.5+offset)) for v,offset in ((r,.025),(g,.005),(b,-.015))]
                rows.append(" ".join(f"{v:.6f}" for v in values))
    return "\n".join(rows)+"\n"

def readiness():
    return {"espeak_ng":bool(shutil.which("espeak-ng")),"piper":bool(shutil.which("piper")),"ffmpeg":bool(shutil.which("ffmpeg")),"neural_voice_verified":False,"compute_lab_dispatch":False}
def speak(root):
    e=shutil.which("espeak-ng");f=shutil.which("ffmpeg")
    require(e and f,"local speech fallback and ffmpeg required")
    tracks=[];timing=[];envelopes={s:[0.0]*FRAMES for s in VOICES}
    for i,(speaker,text,start,end) in enumerate(LINES):
        raw=root/f"raw-{i}.wav";path=root/f"voice-{i}.wav"
        run([e,"-v",VOICES[speaker]["voice"],"-s","165","-w",str(raw),text])
        run([f,"-nostdin","-v","error","-i",str(raw),"-ac","1","-ar","48000","-c:a","pcm_s16le",str(path)])
        with wave.open(str(path),"rb") as a:n=a.getnframes()
        require(0<n<=(end-start)*48000/FPS,"speech exceeds slot")
        local=amplitude_wav(path,FPS,end-start)
        envelopes[speaker][start:end]=local
        timing.append(dict(speaker=speaker,text=text,start=start,end=start+math.ceil(n*FPS/48000),samples=n,alignment="measured utterance duration; RMS only"))
        tracks.append(dict(role="voice",path=path.name,start=start,gain=.82,rights_ok=True,language="pt-BR",listening_approved=False))
    return tracks,timing,envelopes

def frame_image(frame,envelopes):
    """Native 1080x1920 vector-style raster, two original characters in shared scene."""
    im=Image.new("RGB",(W,H),"#122039")
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((55,100,1025,1780),radius=80,fill="#263A53")
    d.ellipse((90,230,600,740),fill="#35536C")
    d.ellipse((570,420,1000,850),fill="#30465F")
    d.rectangle((55,1300,1025,1780),fill="#1E3047")
    d.line((90,1300,990,1300),fill="#4F7181",width=5)
    title=ImageFont.load_default(size=56);body=ImageFont.load_default(size=42)
    d.text((W//2,145),"VIDEIRA - CREATIVE STUDIO",font=title,fill="#D2F0E5",anchor="mt")
    speaker,text,start,end=next(l for l in LINES if l[2]<=frame<l[3])
    for name,x,skin,shirt,hair in [("ana",330,"#E7B597","#BF6696","#54352D"),("leo",750,"#C38D68","#448C9A","#263142")]:
        active=name==speaker
        t=frame/FPS;bob=round(math.sin(t*3+(0 if active else 1))*10)
        y=825+bob
        d.ellipse((x-173,1260,x+173,1340),fill="#18273B")
        d.rounded_rectangle((x-125,y+80,x+125,y+490),radius=70,fill=shirt)
        d.rounded_rectangle((x-45,y+45,x+45,y+145),radius=20,fill=skin)
        d.ellipse((x-125,y-160,x+125,y+95),fill=skin)
        d.pieslice((x-135,y-181,x+135,y+72),180,360,fill=hair)
        # Look toward other character, active speaker gestures.
        gaze=9 if name=="ana" else -9
        blink=frame%47 in (0,1)
        for ex in (x-48,x+48):
            d.ellipse((ex-22,y-56,ex+22,y-24),fill="#FFF6EC" if not blink else skin)
            if not blink:d.ellipse((ex+gaze-9,y-52,ex+gaze+9,y-26),fill="#263142")
            d.line((ex-20,y-70,ex+20,y-72-(8 if active else 0)),fill=hair,width=6)
        mouth=round(4+33*envelopes[name][frame])
        d.ellipse((x-32,y+16,x+32,y+16+mouth),fill="#713C49")
        swing=round(55*math.sin(t*4)) if active else 8
        side=1 if name=="ana" else -1
        d.line((x+side*100,y+180,x+side*155,y+230,x+side*180,y+170+swing),fill=shirt,width=46,joint="curve")
        d.ellipse((x+side*180-23,y+147+swing,x+side*180+23,y+193+swing),fill=skin)
        d.line((x-side*90,y+195,x-side*130,y+350),fill=shirt,width=45)
        d.text((x,y+535),name.upper(),font=body,fill="#D2F0E5" if active else "#91A6B5",anchor="mt")
    # Caption wraps by measured width.
    lines=[];line=""
    for word in text.split():
        candidate=(line+" "+word).strip()
        if d.textlength(candidate,font=body)>840 and line:lines.append(line);line=word
        else:line=candidate
    lines.append(line)
    d.rounded_rectangle((95,1510,985,1710),radius=36,fill="#10233B")
    for i,l in enumerate(lines):d.text((540,1540+i*58),l,font=body,fill="white",anchor="mt")
    d.rounded_rectangle((95,1750,985,1766),radius=8,fill="#53667B")
    d.rounded_rectangle((95,1750,95+max(1,round(890*(frame+1)/FRAMES)),1766),radius=8,fill="#7BE1C4")
    return im

def produce(out):
    out=Path(out).absolute();require(out.parent.is_dir() and not out.exists(),"new output required")
    ff=shutil.which("ffmpeg");require(ff,"ffmpeg required")
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        p=Path(tmp);tracks,timing,env=speak(p)
        music(p/"music.wav",30)
        tracks.append(dict(role="music",path="music.wav",start=0,gain=.50,rights_ok=True))
        events=[dict(kind="chime",frame=i*60,gain=.15,pan=-.5 if i%2==0 else .5) for i in range(6)]
        mixed=mix(dict(fps=FPS,frames=FRAMES,tracks=tracks,events=events,channels=2),p,p/"mix.wav",preview=True)
        (p/"warm.cube").write_text(lut_cube(),encoding="ascii")
        target=p/"video.mp4"
        args=[ff,"-nostdin","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","pipe:0","-i",str(p/"mix.wav"),"-map","0:v:0","-map","1:a:0","-vf","lut3d=warm.cube","-c:v","libx264","-preset","ultrafast","-threads","2","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-movflags","+faststart",str(target)]
        with (p/"ffmpeg.log").open("wb") as err:
            proc=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=err,cwd=p)
            try:
                for n in range(FRAMES):
                    im=frame_image(n,env)
                    if n==90:im.save(p/"frame.png")
                    proc.stdin.write(im.tobytes())
                proc.stdin.close();require(proc.wait(timeout=120)==0,"render failed")
            finally:
                if proc.poll() is None:proc.kill();proc.wait()
        qa=audit(target,dict(width=W,height=H,fps=FPS,frames=FRAMES,audio=True,motion=True))
        require(qa["technical_pass"],"technical QA failed")
        result=dict(schema=1,quality=qa,mix=mixed,timing=timing,voices=VOICES,native_full_hd=True,characters=2,speech_engine="espeak-ng (non-neural)",phonemes_aligned=False,lip_sync="amplitude driven",compute_lab_verified=False,artistic_review=False,publication_authorized=False,lut_applied="Videira Warm")
        (p/"report.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
        out.mkdir()
        for name in ("video.mp4","mix.wav","frame.png","report.json","warm.cube"):shutil.copyfile(p/name,out/name)
    return result
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("output",nargs="?");x=a.parse_args()
    print(json.dumps(produce(x.output) if x.output else readiness(),ensure_ascii=False))