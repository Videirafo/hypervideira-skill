"""Generate a local editorial preview from a validated planning job."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unicodedata
from .editorial_plan import FORMATS
from .editorial_review import revision

STYLES = {
    "studio": ("14202B", "263648", "FFFFFF", "E3B77D", 32),
    "minimal": ("F2EFE9", "FFFFFF", "20252A", "765637", 34),
    "cinema": ("121212", "252525", "F5F5F5", "D8B36A", 30),
    "tech": ("071B30", "133A55", "E8F7FF", "5DD9C1", 33),
    "editorial": ("452F3B", "634C59", "FFF6F0", "F1C9AC", 34),
    "nature": ("16362C", "254D40", "F1F7EB", "D5D09A", 33),
}

def build_args(job, duration, font, output, voice=None, style="studio", motion="static"):
    if not isinstance(style, str) or style not in STYLES:
        raise ValueError("unknown visual style")
    if not isinstance(motion, str) or motion not in ("static", "layered"):
        raise ValueError("unknown motion preset")
    bg, panel, ink, accent, scale = STYLES[style]
    if not isinstance(job, dict) or not isinstance(job.get("content"), dict):
        raise ValueError("invalid job")
    c = job["content"]
    if job.get("job_id") != revision(c) or job.get("dispatch") != "not_authorized":
        raise ValueError("invalid job identity")
    fmt = c.get("format")
    if not isinstance(fmt, str) or fmt not in FORMATS:
        raise ValueError("unsupported format")
    w, h, _ = FORMATS[fmt]
    if (c.get("width"), c.get("height")) != (w, h):
        raise ValueError("dimensions mismatch")
    if job.get("cost_ceiling") != 0 or type(duration) is not int or not 2 <= duration <= 30:
        raise ValueError("invalid preview constraints")
    title = unicodedata.normalize("NFKD", c.get("brief", "")).encode("ascii", "ignore").decode()
    title = re.sub(r"[^A-Za-z0-9 -]", "", title)[:32].strip() or "Editorial preview"
    font = Path(font)
    if not re.fullmatch(r"[A-Za-z0-9_.-]+\.ttf", font.name, re.I):
        raise ValueError("unsupported font filename")
    fade_out = duration - 0.5
    vf = (
        f"drawbox=x=iw*0.08:y=ih*0.12:w=iw*0.84:h=ih*0.76:color=0x{panel}:t=fill,"
        f"drawtext=fontfile={font.name}:text='{title}':fontcolor=0x{ink}:"
        f"fontsize=h/{scale}:x=(w-tw)/2:y=h*0.3,"
        f"drawtext=fontfile={font.name}:text='Editorial preview':fontcolor=0x{accent}:"
        "fontsize=h/40:x=(w-tw)/2:y=h*0.53,"
        f"fade=t=in:st=0:d=0.5,fade=t=out:st={fade_out}:d=0.5"
    )
    if motion == "layered":
        vf = (
            f"drawbox=x=iw*0.08:y=ih*0.12:w=iw*0.84:h=ih*0.76:color=0x{panel}:t=fill,"
            f"drawtext=fontfile={font.name}:text='{title}':fontcolor=0x{ink}:"
            f"fontsize=h/{scale}:x='(w-tw)/2':y='h*0.3+h*0.10*exp(-6*t)':"
            "alpha='min(1,t*4)',"
            f"drawtext=fontfile={font.name}:text='Editorial preview':fontcolor=0x{accent}:"
            "fontsize=h/40:x='(w-tw)/2':y='h*0.53+h*0.08*exp(-6*max(0,t-0.45))':"
            "alpha='min(1,max(0,t-0.45)*4)',"
            f"drawtext=fontfile={font.name}:text='|':fontcolor=0x{accent}:"
            f"fontsize=h/18:x='w*0.12+w*0.73*min(1,t/{duration})':y=h*0.78,"
            f"fade=t=in:st=0:d=0.25,fade=t=out:st={fade_out}:d=0.5"
        )
    args = ["-hide_banner", "-loglevel", "error", "-n", "-f", "lavfi", "-i",
            f"color=c=0x{bg}:s={w}x{h}:r=30:d={duration}"]
    if voice:
        args += ["-i", str(Path(voice).resolve()), "-map", "0:v:0", "-map", "1:a:0",
                 "-af", "apad", "-c:a", "aac", "-shortest"]
    else:
        args += ["-an"]
    args += ["-vf", vf, "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
             "-pix_fmt", "yuv420p", "-threads", "2", "-t", str(duration),
             str(Path(output).resolve())]
    return args

def render(job, duration, ffmpeg, font, output, voice=None, style="studio", motion="static"):
    ffmpeg, font, output = (Path(x).resolve() for x in (ffmpeg, font, output))
    if output.suffix.lower() != ".mp4" or output.exists():
        raise ValueError("new MP4 output required")
    if not ffmpeg.is_file() or not font.is_file():
        raise ValueError("local executable and font required")
    if voice and not Path(voice).is_file():
        raise ValueError("voice file missing")
    args = build_args(job, duration, font, output, voice, style, motion)
    subprocess.run([str(ffmpeg), *args], cwd=font.parent, check=True, timeout=180)
    subprocess.run([str(ffmpeg), "-hide_banner", "-v", "error", "-i", str(output),
                    "-f", "null", "-"], check=True, timeout=180)
    with output.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    return {"status":"decoded_preview", "sha256":digest, "bytes":output.stat().st_size,
            "job_id":job["job_id"], "style":style, "motion":motion, "publication":"not_authorized",
            "visual_audio_approval":"pending"}

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("job", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--ffmpeg", required=True)
    p.add_argument("--font", required=True)
    p.add_argument("--voice")
    p.add_argument("--duration", type=int, default=6)
    p.add_argument("--style", choices=sorted(STYLES), default="studio")
    p.add_argument("--motion", choices=("static", "layered"), default="static")
    a = p.parse_args(argv)
    with a.job.open("rb") as f:
        raw = f.read(1024*1024+1)
    if len(raw)>1024*1024:
        p.error("oversized job")
    print(json.dumps(render(json.loads(raw), a.duration, a.ffmpeg, a.font,
                            a.output, a.voice, a.style, a.motion), indent=2))
    return 0