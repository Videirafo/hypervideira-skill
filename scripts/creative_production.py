"""Bounded synthetic audiovisual qualification; explicit local tools, no network dispatch."""
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import wave

from .creative_profiles import plan, composition
from .validate import ROOT

FORMATS = {"15-vertical":(15,1080,1920), "30-landscape":(30,1920,1080)}
NARRATION = ("Ideias ganham forma e movimento.", "Dados criam profundidade visual.", "Cada cena tem ritmo e impacto.")

def format_spec(name):
    if not isinstance(name,str) or name not in FORMATS:
        raise ValueError("Unsupported qualification format")
    return FORMATS[name]

def private_root(path):
    path=Path(path).resolve(strict=True)
    if not path.is_dir() or path==ROOT or ROOT in path.parents or (os.name=="posix" and path.stat().st_mode & 0o077):
        raise ValueError("Owner-only media directory outside repository required")
    return path

def trusted_file(path):
    if path is None:
        raise ValueError("Explicit local tool or asset required")
    p=Path(path).resolve(strict=True)
    if not p.is_file():
        raise ValueError("Local file required")
    return p

def run(args,timeout=60,**kwargs):
    # Caller supplies tools; arguments and text are fixed synthetic data.
    return subprocess.run([str(x) for x in args],check=True,timeout=timeout,
                          stdout=subprocess.PIPE,stderr=subprocess.PIPE,**kwargs).stdout

def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def stamp(seconds):
    ms=round(seconds*1000)
    return "%02d:%02d:%02d,%03d"%(ms//3600000,(ms//60000)%60,(ms//1000)%60,ms%1000)

def make_audio(work,seconds,piper,model,ffmpeg):
    piper,model=trusted_file(piper),trusted_file(model)
    config=trusted_file(str(model)+".json")
    metadata=json.loads(config.read_text(encoding="utf-8"))
    if metadata.get("language",{}).get("code")!="pt_BR":
        raise ValueError("Explicit Brazilian Portuguese model required")
    span=seconds//3
    cues=[]
    rate=48000
    track=bytearray()
    for i,text in enumerate(NARRATION):
        output=work/("voice%d.wav"%i)
        run([piper,"-m",model,"-c",config,"-f",output],timeout=45,input=(text+"\n").encode())
        pcm=run([ffmpeg,"-v","error","-i",output,"-ar",str(rate),"-ac","1","-f","s16le","-"],timeout=15)
        length=len(pcm)/2/rate
        if not 0.2<=length<=span-.6:
            raise ValueError("Voice exceeds scene budget")
        delay=round(rate*.25)
        pad=span*rate-delay-len(pcm)//2
        track.extend(b"\0\0"*delay+pcm+b"\0\0"*pad)
        cues.append({"start":i*span+.25,"end":i*span+.25+length,"text":text})
    voice=work/"voice.wav"
    with wave.open(str(voice),"wb") as f:
        f.setparams((1,2,rate,0,"NONE","not compressed")); f.writeframes(track)
    # Three original, quiet synthesized transition cues. No downloaded music.
    effects=work/"effects.wav"
    with wave.open(str(effects),"wb") as f:
        f.setparams((1,2,rate,0,"NONE","not compressed"))
        frames=bytearray(seconds*rate*2)
        for i in range(3):
            for j in range(rate//5):
                t=j/rate; amp=int(1800*math.sin(2*math.pi*(440+110*i)*t)*math.sin(math.pi*t/.2)**2)
                struct.pack_into("<h",frames,2*(i*span*rate+j),amp)
        f.writeframes(frames)
    subtitle=work/"captions.srt"
    subtitle.write_text("".join(f"{i+1}\n{stamp(c['start'])} --> {stamp(c['end'])}\n{c['text']}\n\n" for i,c in enumerate(cues)),encoding="utf-8")
    return cues,voice,effects

def portrait_html(seconds):
    text=composition(seconds).replace("width:960px;height:540px","width:540px;height:960px").replace('data-width="960" data-height="540"','data-width="540" data-height="960"')
    css=""" .copy{left:42px;top:220px;width:450px}.label{font-size:14px}h1{font-size:49px;max-width:435px;overflow-wrap:break-word}p{font-size:22px}.shape{top:55px;right:15px;width:190px;height:190px}.orbit{bottom:210px;right:45px;width:160px;height:160px}.line{left:42px;bottom:180px;width:450px}.counter{bottom:115px}.glass-hud .copy{left:32px;top:240px;width:476px;padding:18px}.glass-hud h1{font-size:45px}.theatrical .copy{top:260px}.theatrical h1{font-size:50px}.theatrical .shape{width:330px;height:330px;right:-95px;top:-70px} """
    return text.replace("</style>",css+"</style>",1)

def hyperframes_render(work,spec,hyperframes,gsap,ffmpeg):
    seconds,w,h=format_spec(spec)
    hyperframes=trusted_file(hyperframes);gsap=trusted_file(gsap)
    if not run([hyperframes,"--version"],timeout=15).decode().strip().endswith("0.10.46"):
        raise ValueError("Unqualified HyperFrames version")
    comp=work/"composition";comp.mkdir()
    (comp/"index.html").write_text(portrait_html(seconds) if h>w else composition(seconds),encoding="utf-8")
    shutil.copyfile(gsap,comp/"gsap.min.js")
    (comp/"hyperframes.json").write_text(json.dumps({"paths":{"blocks":"compositions","components":"compositions/components","assets":"assets"},"media":{"autoProxy":True}}),encoding="utf-8")
    env={**os.environ,"HYPERFRAMES_NO_TELEMETRY":"1","DO_NOT_TRACK":"1"}
    output=work/"picture.mp4"
    run([hyperframes,"render",comp,"--fps","30","--workers","1","--quality","draft","--no-browser-gpu","--strict","--no-best-effort","--no-wait","--resolution","portrait" if h>w else "landscape","-o",output],timeout=220,env=env)
    return output

def ffmpeg_render(work,spec,ffmpeg,font):
    from PIL import Image,ImageDraw,ImageFont
    seconds,w,h=format_spec(spec)
    font=trusted_file(font)
    segments=[]
    for i,s in enumerate(plan(seconds)["scenes"]):
        # Original procedural layers at output resolution; this is not depth estimation.
        im=Image.new("RGB",(w,h),s["ground"]);d=ImageDraw.Draw(im)
        z=min(w,h); margin=round(z*.085); top=round(h*.27)
        d.rounded_rectangle((round(w*.63),round(h*.07),round(w*.96),round(h*.45)),radius=round(z*.045),fill=s["accent"])
        d.ellipse((round(w*.61),round(h*.49),round(w*.89),round(h*.49+z*.28)),outline=s["secondary"],width=round(z*.022))
        d.rounded_rectangle((margin,top,round(w*.90),round(h*.65)),radius=round(z*.025),fill=s["ground"])
        font_title=ImageFont.truetype(str(font),round(z*.07))
        font_small=ImageFont.truetype(str(font),round(z*.031))
        d.text((margin,top),f"VIDEIRA / 0{i+1}",font=font_small,fill=s["ink"])
        lines=[];line=""
        for word in s["title"].split():
            test=(line+" "+word).strip()
            if line and d.textlength(test,font=font_title)>w-2*margin:
                lines.append(line);line=word
            else:line=test
        lines.append(line)
        d.multiline_text((margin,top+round(z*.08)),"\n".join(lines),font=font_title,fill=s["ink"],spacing=round(z*.015))
        d.rectangle((margin,round(h*.74),round(w*.88),round(h*.74+z*.006)),fill=s["accent"])
        still=work/f"scene{i}.png"; im.save(still)
        seg=work/f"scene{i}.mp4"; frames=(s["end"]-s["start"])*30
        # Pan and zoom are planar, deterministic camera movement.
        run([ffmpeg,"-v","error","-n","-i",still,"-vf",f"zoompan=z='1+0.035*on/{frames}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s={w}x{h}:fps=30,format=yuv420p","-frames:v",str(frames),"-c:v","libx264","-preset","ultrafast","-threads","2",seg],timeout=80)
        segments.append(seg)
    concat=work/"concat.txt";concat.write_text("".join(f"file '{x.name}'\n" for x in segments),encoding="ascii")
    output=work/"picture-fallback.mp4"
    run([ffmpeg,"-v","error","-n","-f","concat","-safe","1","-i",concat,"-c","copy",output],timeout=30)
    return output

def inspect_media(path,spec,ffmpeg,ffprobe,cues):
    seconds,w,h=format_spec(spec)
    before=sha(path)
    data=json.loads(run([ffprobe,"-v","error","-count_frames","-show_streams","-show_format","-of","json",path],timeout=50))
    video=next(s for s in data["streams"] if s["codec_type"]=="video")
    audio=next(s for s in data["streams"] if s["codec_type"]=="audio")
    sample_hashes=[]; luminance=[]
    for t in (seconds/6,seconds/2,5*seconds/6):
        rgb=run([ffmpeg,"-v","error","-ss",str(t),"-i",path,"-frames:v","1","-vf","scale=64:64,format=gray","-f","rawvideo","-"],timeout=12)
        if len(rgb)!=4096: raise ValueError("Missing decoded sample")
        sample_hashes.append(hashlib.sha256(rgb).hexdigest())
        luminance.append(round(sum(rgb)/len(rgb),2))
    measured=subprocess.run([str(ffmpeg),"-hide_banner","-i",str(path),"-vn","-af","loudnorm=I=-14:TP=-1:LRA=7:print_format=json","-f","null","-"],capture_output=True,check=True,timeout=40)
    report=json.loads("{"+measured.stderr.decode(errors="replace").rsplit("{",1)[1].strip())
    integrated=float(report["input_i"]); peak=float(report["input_tp"])
    passed=(before==sha(path) and (video["width"],video["height"])==(w,h) and video["codec_name"]=="h264"
            and video["r_frame_rate"]=="30/1" and int(video["nb_read_frames"])==seconds*30
            and abs(float(data["format"]["duration"])-seconds)<.1 and abs(float(audio["duration"])-seconds)<.1
            and len(set(sample_hashes))==3 and all(12<x<243 for x in luminance)
            and math.isfinite(integrated) and math.isfinite(peak) and -17<=integrated<=-11 and peak<=-.5
            and len(cues)==3 and all(0<=c["start"]<c["end"]<=seconds for c in cues))
    return {"passed":passed,"sha256":before,"width":w,"height":h,"frames":int(video["nb_read_frames"]),
            "seconds":seconds,"fps":30,"audio_codec":audio["codec_name"],"integrated_lufs":integrated,"true_peak_dbtp":peak,
            "sample_luminance":luminance,"distinct_samples":len(set(sample_hashes)),
            "captions":"scene-level measured voice clip intervals","human_review":"pending",
            "neural_segmentation":False,"neural_depth":False,"publication_authorized":False}

def produce(spec,root,*,piper,model,font,hyperframes=None,gsap=None,allow_fallback=False,ffmpeg="ffmpeg",ffprobe="ffprobe"):
    seconds,w,h=format_spec(spec)
    root=private_root(root)
    work=Path(tempfile.mkdtemp(prefix="production-",dir=root))
    ffmpeg=trusted_file(shutil.which(str(ffmpeg)));ffprobe=trusted_file(shutil.which(str(ffprobe)))
    cues,voice,effects=make_audio(work,seconds,piper,model,ffmpeg)
    primary_failed=False
    try:
        picture=hyperframes_render(work,spec,hyperframes,gsap,ffmpeg);engine="hyperframes"
    except (OSError,ValueError,subprocess.SubprocessError):
        if not allow_fallback: raise
        primary_failed=True;picture=ffmpeg_render(work,spec,ffmpeg,font);engine="ffmpeg"
    output=work/"final.mp4"
    # Local subtitle path is a fixed basename and never supplied by a queued task.
    run([ffmpeg,"-v","error","-n","-i",picture,"-i",voice,"-i",effects,
         "-vf","subtitles=captions.srt:force_style='FontName=DejaVu Sans,FontSize=18,Outline=2,MarginV=26'",
         "-filter_complex","[1:a][2:a]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=7[a]",
         "-map","0:v:0","-map","[a]","-c:v","libx264","-preset","ultrafast","-threads","2","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-ar","48000","-t",str(seconds),output],timeout=120,cwd=work)
    report=inspect_media(output,spec,ffmpeg,ffprobe,cues)
    report.update(engine=engine,primary_failed=primary_failed,artifact=work.name+"/final.mp4",voice="piper-pt-BR",
                  caption_cues=cues,source="synthetic",depth="procedural only")
    (work/"receipt.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    return report
