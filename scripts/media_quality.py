"""Bounded offline technical media audit; never authorizes publication."""
import argparse
import array
import hashlib
import json
import math
from pathlib import Path
from fractions import Fraction
import shutil
import subprocess
import sys

from .design_to_motion import require, integer

W,H=96,54
SAMPLE_FPS=4
RATE=16000
MAX_SECONDS=120
REVIEW=["character_identity","caption_readability","safe_areas","pronunciation",
        "semantic_audio_sync","visual_intent","rights_and_approvals"]


def run(args,timeout=120):
    return subprocess.run(args,stdin=subprocess.DEVNULL,capture_output=True,check=True,timeout=timeout).stdout


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def visual_metrics(raw):
    stride=W*H
    require(len(raw)>=stride and len(raw)%stride==0,"invalid video samples")
    count=len(raw)//stride
    previous=None;freeze=0;longest=0;black=0;edge=0.;changes=[]
    for start in range(0,len(raw),stride):
        frame=raw[start:start+stride]
        if sum(frame)/stride<12: black+=1
        edge+=sum(abs(frame[i]-frame[i-1]) for i in range(1,stride) if i%W)/(H*(W-1))
        if previous is not None:
            change=sum(abs(a-b) for a,b in zip(previous,frame))/stride
            changes.append(change)
            freeze=freeze+1 if change<.5 else 0
            longest=max(freeze,longest)
        previous=frame
    return dict(sample_fps=SAMPLE_FPS,samples=count,black_fraction=round(black/count,4),
                longest_low_motion_seconds=longest/SAMPLE_FPS,
                mean_horizontal_edge_contrast=round(edge/count,3),
                mean_frame_difference=round(sum(changes)/max(1,len(changes)),3))


def audio_metrics(raw):
    require(len(raw)>0 and len(raw)%2==0,"invalid audio samples")
    a=array.array("h");a.frombytes(raw)
    if sys.byteorder!="little":a.byteswap()
    peak=max(abs(v) for v in a)
    rms=math.sqrt(sum(v*v for v in a)/len(a))/32768
    block=RATE//4
    silent=0;blocks=0;run_length=0;longest=0
    for start in range(0,len(a),block):
        part=a[start:start+block]
        if len(part)<block//2:continue
        blocks+=1
        quiet=math.sqrt(sum(v*v for v in part)/len(part))/32768<.00316
        silent+=quiet
        run_length=run_length+1 if quiet else 0
        longest=max(longest,run_length)
    return dict(sample_rate=RATE,duration_seconds=round(len(a)/RATE,4),
                rms_dbfs=round(20*math.log10(max(rms,1e-9)),2),
                peak_dbfs=round(20*math.log10(max(peak/32768,1e-9)),2),
                near_full_scale_fraction=round(sum(abs(v)>=32760 for v in a)/len(a),7),
                silence_fraction=round(silent/max(blocks,1),4),
                longest_silence_seconds=longest*.25)


def audit(path,expected):
    path=Path(path)
    require(path.is_file() and not path.is_symlink() and path.suffix.lower()==".mp4"
            and 0<path.stat().st_size<=512*1024*1024,"invalid local MP4")
    require(isinstance(expected,dict) and set(expected)=={"width","height","fps","frames","audio","motion"},
            "invalid expected profile")
    w=integer(expected["width"],2,1920);h=integer(expected["height"],2,1920)
    fps=integer(expected["fps"],1,60);frames=integer(expected["frames"],1,fps*MAX_SECONDS)
    require(w*h<=1920*1080 and type(expected["audio"]) is bool
            and type(expected["motion"]) is bool,"invalid expected profile")
    ffmpeg,ffprobe=shutil.which("ffmpeg"),shutil.which("ffprobe")
    require(ffmpeg and ffprobe,"FFmpeg and FFprobe required")
    before=sha(path)
    base=[ffmpeg,"-nostdin","-v","error","-threads","2","-filter_threads","2",
          "-protocol_whitelist","file,pipe","-i",str(path)]
    info=json.loads(run([ffprobe,"-v","error","-protocol_whitelist","file,pipe",
                          "-show_streams","-show_format","-of","json",str(path)],30))
    duration=float(info["format"]["duration"])
    require(math.isfinite(duration) and 0<duration<=MAX_SECONDS+.5,"duration exceeds audit budget")
    videos=[s for s in info["streams"] if s["codec_type"]=="video"]
    audios=[s for s in info["streams"] if s["codec_type"]=="audio"]
    require(len(videos)==1 and len(audios)<=1,"unsupported stream layout")
    v=videos[0]
    require(0<int(v["width"])<=1920 and 0<int(v["height"])<=1920
            and int(v["width"])*int(v["height"])<=1920*1080
            and 0<Fraction(v["avg_frame_rate"])<=60,"source exceeds audit limits")
    # Frame-count and strict decode, independently of the container's declared count.
    decoded=json.loads(run([ffprobe,"-v","error","-protocol_whitelist","file,pipe","-count_frames",
        "-select_streams","v:0","-show_entries","stream=nb_read_frames","-of","json",str(path)]))
    actual_frames=int(decoded["streams"][0]["nb_read_frames"])
    run(base+["-xerror","-map","0:v:0","-map","0:a:0?","-f","null","-"])
    errors=[];warnings=[]
    if (v["width"],v["height"])!=(w,h):errors.append("dimensions_mismatch")
    if Fraction(v["avg_frame_rate"])!=fps:errors.append("fps_mismatch")
    if actual_frames!=frames:errors.append("frame_count_mismatch")
    if v["codec_name"]!="h264" or v.get("pix_fmt")!="yuv420p":errors.append("delivery_format_mismatch")
    if abs(duration-frames/fps)>.12:errors.append("duration_mismatch")
    if bool(audios)!=expected["audio"]:errors.append("audio_presence_mismatch")
    raw=run(base+["-map","0:v:0","-an","-vf",f"fps={SAMPLE_FPS},scale={W}:{H},format=gray",
                  "-frames:v",str(SAMPLE_FPS*(MAX_SECONDS+1)),"-f","rawvideo","pipe:1"])
    visual=visual_metrics(raw)
    if expected["motion"] and visual["longest_low_motion_seconds"]>=1.5:warnings.append("possible_frozen_sequence")
    if visual["black_fraction"]>.1:warnings.append("dark_sequence_review")
    if visual["mean_horizontal_edge_contrast"]<1.0:warnings.append("low_edge_contrast_review")
    audio=None
    if audios:
        a=audios[0]
        raw=run(base+["-map","0:a:0","-vn","-ac","1","-ar",str(RATE),"-t",str(MAX_SECONDS+.5),
                      "-f","s16le","pipe:1"])
        audio=audio_metrics(raw)
        if a["codec_name"]!="aac":errors.append("audio_codec_mismatch")
        if abs(audio["duration_seconds"]-frames/fps)>.15:errors.append("audio_duration_mismatch")
        if audio["rms_dbfs"]<-55:errors.append("effectively_silent_audio")
        if audio["near_full_scale_fraction"]>0:warnings.append("possible_clipping")
        if audio["longest_silence_seconds"]>=2:warnings.append("long_silence_review")
    require(sha(path)==before,"source changed during audit")
    return dict(schema=1,sha256=before,decision="NO-GO" if errors else "REVIEW_REQUIRED",
                technical_pass=not errors,errors=errors,warnings=warnings,
                media=dict(width=v["width"],height=v["height"],fps=str(v["avg_frame_rate"]),
                           frames=actual_frames,duration_seconds=duration,audio_present=bool(audios),audio_channels=int(audios[0]["channels"]) if audios else 0),
                visual=visual,audio=audio,manual_review=REVIEW,publication_authorized=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("video",type=Path);p.add_argument("profile",type=Path)
    args=p.parse_args()
    try:
        require(args.profile.stat().st_size<=16384,"profile too large")
        report=audit(args.video,json.loads(args.profile.read_text(encoding="utf-8")))
        print(json.dumps(report,indent=2));return 0 if report["technical_pass"] else 2
    except (OSError,ValueError,TypeError,KeyError,IndexError,ZeroDivisionError,subprocess.SubprocessError):
        print(json.dumps({"decision":"NO-GO","technical_pass":False,"error":"audit_failed",
                          "publication_authorized":False}));return 2


if __name__=="__main__":
    sys.exit(main())
