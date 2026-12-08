"""V6: local timed text overlays and optional PCM WAV soundtrack."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import wave

from .design_to_motion import compile_storyboard, require, integer, COLOR
from .design_render import preflight, raster_frame, render_mp4, verify_video, render_segmented
from .design_world import validate_worlds
from .world_engine_pro import validate_pro
from .cinematic_camera import validate_camera
from .physics_engine import validate_physics, bake_track
from .design_director import validate_shots, directed_background
from .design_performance import validate_performance, amplitude_wav, validate_phonemes
from .design_sprite import validate_sprite, prepare_sprite, composite_sprite


def compile_av(source, segmented=False):
    require(isinstance(source, dict), "invalid project")
    p = compile_storyboard(source.get("storyboard", source))
    w, h, frames = preflight(p, True, segmented)
    cues = source.get("overlays", [])
    require(isinstance(cues, list) and len(cues) <= 100, "invalid overlays")
    result = []
    for cue in cues:
        require(isinstance(cue, dict), "invalid overlay")
        text = cue["text"]
        require(isinstance(text, str) and 1 <= len(text.strip()) <= 240
                and text.count("\n") <= 3 and all(ord(c) >= 32 or c == "\n" for c in text),
                "invalid overlay text")
        start = integer(cue["start"], 0, frames-1)
        end = integer(cue["end"], start+1, frames)
        fade = integer(cue.get("fade", 0), 0, (end-start)//2)
        size = integer(cue.get("size", 32), 10, min(180, h))
        x, y = integer(cue["x"], 0, w-1), integer(cue["y"], 0, h-1)
        color = cue.get("color", "#FFFFFF")
        require(isinstance(color, str) and COLOR.fullmatch(color), "invalid overlay color")
        role = cue.get("role", "title")
        require(role in ("title", "caption"), "invalid role")
        result.append(dict(text=text,start=start,end=end,fade=fade,size=size,
                           x=x,y=y,color=color,role=role))
    worlds=validate_worlds(source.get('worlds', []), frames)
    validate_shots(source.get('shots', []), worlds)
    validate_pro(source.get('worldPro', []), worlds)
    validate_camera(source.get('cameraPro', []), worlds)
    validate_physics(source.get('physics', []), worlds, w, h, p['fps'])
    performances=validate_performance(source.get('performances', []), worlds, frames)
    validate_phonemes(source.get('phonemes',[]),performances,frames)
    require(type(source.get('voiceMotion',False)) is bool,'invalid voiceMotion')
    validate_sprite(source.get('sprite'),w,h)
    return p, result


def prepare_overlays(project, cues, font=None, segmented=False):
    from PIL import ImageFont, ImageDraw, Image
    w,h,_ = preflight(project, True, segmented)
    output = []
    for cue in cues:
        size = cue["size"]
        face = ImageFont.truetype(str(font), size) if font else ImageFont.load_default(size=size)
        probe = ImageDraw.Draw(Image.new("RGBA",(1,1)))
        box = probe.multiline_textbbox((0,0),cue["text"],font=face,spacing=4,stroke_width=1)
        width,height = box[2]-box[0]+4,box[3]-box[1]+4
        require(width>0 and height>0 and cue["x"]+width<=w and cue["y"]+height<=h,
                "overlay does not fit canvas")
        tile = Image.new("RGBA",(width,height))
        ImageDraw.Draw(tile).multiline_text((2-box[0],2-box[1]),cue["text"],
            font=face,fill=cue["color"],spacing=4,stroke_width=1,stroke_fill="#10131C")
        output.append((cue,tile))
    return output


def overlay_frame(project, frame, prepared, worlds=(), shots=(), performances=(), envelope=(), sprite=None, world_pro=(), camera_pro=(), physics_poses=(),visemes=()):
    w,h=(project["canvas"][k] for k in ("width","height"))
    background=directed_background(worlds,shots,w,h,frame,project["fps"],performances,envelope,world_pro,camera_pro,physics_poses,visemes) if worlds else None
    image = composite_sprite(raster_frame(project,frame,background).convert("RGBA"),sprite)
    for cue,tile in prepared:
        if not cue["start"] <= frame < cue["end"]:
            continue
        fade=cue["fade"]
        alpha=min(1,(frame-cue["start"]+1)/fade,(cue["end"]-frame)/fade) if fade else 1
        current=tile
        if alpha<1:
            current=tile.copy()
            current.putalpha(tile.getchannel("A").point(lambda a: round(a*alpha)))
        image.alpha_composite(current,(cue["x"],cue["y"]))
    return image.convert("RGB")


def srt(cues, fps):
    def stamp(frame):
        ms=round(frame*1000/fps)
        hours,ms=divmod(ms,3600000);minutes,ms=divmod(ms,60000);seconds,ms=divmod(ms,1000)
        return f"{hours:02}:{minutes:02}:{seconds:02},{ms:03}"
    captions=sorted((c for c in cues if c["role"]=="caption"),key=lambda c:c["start"])
    return "\n\n".join(f'{i}\n{stamp(c["start"])} --> {stamp(c["end"])}\n{c["text"]}'
                       for i,c in enumerate(captions,1))+("\n" if captions else "")


def check_wav(path):
    require(path.is_file() and not path.is_symlink() and path.suffix.lower()==".wav"
            and 0<path.stat().st_size<=32*1024*1024,"invalid local WAV")
    with wave.open(str(path),"rb") as f:
        require(f.getnchannels() in (1,2) and f.getsampwidth()==2
                and f.getframerate() in (22050,24000,44100,48000)
                and f.getcomptype()=="NONE" and f.getnframes()>0,"PCM16 WAV required")
        seconds=f.getnframes()/f.getframerate()
        require(seconds<=120,"audio exceeds 120 seconds")
        return seconds


def render_av(source,destination,audio=None,font=None,character=None,segmented=False,voice_audio=None):
    p,cues=compile_av(source,segmented)
    destination=Path(destination).absolute()
    require(destination.suffix.lower()==".mp4" and not destination.exists()
            and not destination.is_symlink(),"new MP4 destination required")
    prepared=prepare_overlays(p,cues,font,segmented)
    sprite=prepare_sprite(character,source.get('sprite'),p['canvas']['width'],p['canvas']['height'])
    worlds=validate_worlds(source.get('worlds', []),p['durationFrames'])
    shots=validate_shots(source.get('shots', []),worlds)
    world_pro=validate_pro(source.get('worldPro', []),worlds)
    camera_pro=validate_camera(source.get('cameraPro', []),worlds)
    physics=validate_physics(source.get('physics', []),worlds,p['canvas']['width'],p['canvas']['height'],p['fps'])
    physics_poses,impact_events=bake_track(physics,worlds,p['fps'],p['durationFrames'])
    performances=validate_performance(source.get('performances',[]),worlds,p['durationFrames'])
    visemes=validate_phonemes(source.get('phonemes',[]),performances,p['durationFrames'])
    require(not visemes or voice_audio is not None,'phonemes require separately reviewed clean narration')
    if voice_audio is not None:
        require(check_wav(Path(voice_audio))<=p['durationFrames']/p['fps']+.02,'clean narration exceeds timeline')
    envelope=[]
    require(not source.get('voiceMotion',False) or (audio is not None and performances),'voice motion needs audio and performance cues')
    if audio is not None:
        audio=Path(audio).absolute()
        require(check_wav(audio)<=p["durationFrames"]/p["fps"]+0.02,
                "audio is longer than video; adjust storyboard")
        if source.get("voiceMotion",False):envelope=amplitude_wav(voice_audio or audio,p["fps"],p["durationFrames"])
    with tempfile.TemporaryDirectory(dir=destination.parent) as folder:
        silent=Path(folder)/"silent.mp4"
        renderer=render_segmented if segmented else render_mp4
        report=renderer(p,silent,frame_renderer=lambda proj,i:overlay_frame(proj,i,prepared,worlds,shots,performances,envelope,sprite,world_pro,camera_pro,physics_poses,visemes))
        segment_count=report.get('segments',1)
        final=silent
        if audio is not None:
            ffmpeg,ffprobe=shutil.which("ffmpeg"),shutil.which("ffprobe")
            final=Path(folder)/"sound.mp4"
            duration=p["durationFrames"]/p["fps"]
            subprocess.run([ffmpeg,"-nostdin","-v","error","-i",str(silent),"-f","wav",
                "-i",str(audio),"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac",
                "-af","apad","-t",str(duration),"-b:a","128k","-movflags","+faststart",
                str(final)],check=True,capture_output=True,timeout=120)
            report=verify_video(final,p,ffprobe,segmented)
            probe=json.loads(subprocess.check_output([ffprobe,"-v","error","-select_streams","a:0",
                "-show_entries","stream=codec_name,duration","-of","json",str(final)],timeout=30))
            stream=probe["streams"][0]
            require(stream["codec_name"]=="aac" and abs(float(stream["duration"])-duration)<0.1,
                    "audio metadata mismatch")
            report["audio"]=True
        report["overlays"]=len(cues)
        report["worlds"]=len(worlds)
        report["shots"]=len(shots)
        report["worldPro"]=len(world_pro)
        report["cameraPro"]=len(camera_pro)
        report["physicsImpactEvents"]=impact_events
        report["performances"]=len(performances)
        report["sprite"]=source.get("sprite",{}).get("sha256") if sprite else None
        report["voiceMotion"]="imported_phonemes" if visemes else "amplitude" if envelope else "off"
        report["segments"]=segment_count
        os.link(final,destination)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path);parser.add_argument("output",type=Path)
    parser.add_argument("--audio",type=Path);parser.add_argument("--font",type=Path)
    parser.add_argument("--segmented",action="store_true");parser.add_argument("--voice-audio",type=Path)
    parser.add_argument("--srt",type=Path);parser.add_argument("--character",type=Path)
    args=parser.parse_args()
    try:
        require(args.input.stat().st_size<=8*1024*1024,"input too large")
        source=json.loads(args.input.read_text(encoding="utf-8"))
        p,cues=compile_av(source,args.segmented)
        if args.srt:
            require(not args.srt.exists() and not args.srt.is_symlink()
                    and args.srt.suffix.lower()==".srt","new SRT destination required")
        report=render_av(source,args.output,args.audio,args.font,args.character,args.segmented,args.voice_audio)
        if args.srt:
            with args.srt.open("x",encoding="utf-8") as f:f.write(srt(cues,p["fps"]))
        print(json.dumps(report,indent=2))
    except (ValueError,TypeError,KeyError,AttributeError,OSError,ImportError,OverflowError,
            wave.Error,subprocess.SubprocessError) as exc:
        parser.exit(2,"AV render rejected: "+str(exc)[:160]+"\n")


if __name__=="__main__":
    main()
