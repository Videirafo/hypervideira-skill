"""Measure technical quality of bounded local audiovisual deliveries, not artistic approval."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
from fractions import Fraction

def measure(meta, audio, width, height, fps, frames):
    if any(type(x) is not int or x <= 0 for x in (width,height,fps,frames)):
        raise ValueError("invalid expectations")
    blockers=[]
    streams=meta.get("streams",[])
    video=[s for s in streams if s.get("codec_type")=="video"]
    sound=[s for s in streams if s.get("codec_type")=="audio"]
    if len(video)!=1 or len(sound)!=1:
        blockers.append("expected_one_video_and_one_audio")
    if len(video)==1:
        v=video[0]
        try:
            if (v["width"],v["height"],Fraction(v["avg_frame_rate"]),int(v["nb_read_frames"]))!=(width,height,Fraction(fps),frames):
                blockers.append("video_metadata_mismatch")
        except (KeyError,ValueError,TypeError,ZeroDivisionError):
            blockers.append("video_metadata_missing")
        if v.get("codec_name")!="h264":
            blockers.append("unsupported_video_codec")
    if len(sound)==1 and sound[0].get("codec_name")!="aac":
        blockers.append("unsupported_audio_codec")
    try:
        duration=float(meta["format"]["duration"])
        if not math.isfinite(duration) or abs(duration-frames/fps)>0.05:
            blockers.append("duration_mismatch")
    except (KeyError,ValueError,TypeError):
        blockers.append("duration_missing")
    summary=audio[audio.rfind("Summary:"):] if "Summary:" in audio else ""
    def last(pattern):
        matches=re.findall(pattern,summary)
        return float(matches[-1]) if matches else None
    loudness=last(r"I:\s*([-+]?\d+(?:\.\d+)?)\s*LUFS")
    peak=last(r"Peak:\s*([-+]?\d+(?:\.\d+)?)\s*dBFS")
    if loudness is None or not -19<=loudness<=-13:
        blockers.append("integrated_loudness_outside_target")
    if peak is None or peak> -1:
        blockers.append("true_peak_outside_target")
    return {"status":"TECHNICAL_PASS" if not blockers else "NO-GO",
            "blockers":blockers,"integrated_lufs":loudness,"true_peak_dbfs":peak,
            "artistic_approval":"pending","listening_approval":"pending",
            "publication":"not_authorized"}

def inspect(media, ffmpeg, ffprobe, width, height, fps, frames):
    media=Path(media)
    if media.is_symlink() or not media.is_file() or media.suffix.lower()!=".mp4" or not 0<media.stat().st_size<=512*1024*1024:
        raise ValueError("bounded local MP4 required")
    ffmpeg,ffprobe=(Path(x).resolve(strict=True) for x in (ffmpeg,ffprobe))
    if not ffmpeg.is_file() or not ffprobe.is_file():
        raise ValueError("explicit local executables required")
    media=media.resolve(strict=True)
    def digest():
        with media.open("rb") as f:
            return hashlib.file_digest(f,"sha256").hexdigest()
    before=digest()
    data=subprocess.check_output([str(ffprobe),"-v","error","-count_frames","-show_entries",
        "stream=codec_type,codec_name,width,height,avg_frame_rate,nb_read_frames:format=duration",
        "-of","json",str(media)],timeout=90)
    meta=json.loads(data)
    subprocess.run([str(ffmpeg),"-nostdin","-v","error","-xerror","-i",str(media),
        "-map","0:v:0","-map","0:a:0","-f","null","-"],check=True,timeout=180)
    audio=subprocess.run([str(ffmpeg),"-nostdin","-hide_banner","-i",str(media),"-vn",
        "-af","ebur128=peak=true","-f","null","-"],capture_output=True,text=True,
        encoding="utf-8",errors="replace",check=True,timeout=90).stderr
    result=measure(meta,audio,width,height,fps,frames)
    if digest()!=before:
        raise ValueError("media changed during inspection")
    return {**result,"sha256":before,"bytes":media.stat().st_size,"metadata":meta,"decode":"pass"}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("media");p.add_argument("output")
    p.add_argument("--ffmpeg",required=True);p.add_argument("--ffprobe",required=True)
    for field in ("width","height","fps","frames"):
        p.add_argument("--"+field,required=True,type=int)
    a=p.parse_args(argv)
    result=inspect(a.media,a.ffmpeg,a.ffprobe,a.width,a.height,a.fps,a.frames)
    with Path(a.output).open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2,allow_nan=False))
    return int(result["status"]!="TECHNICAL_PASS")