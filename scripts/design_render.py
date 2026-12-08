"""Bounded offline solid-layer SVG and MP4 renderer."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from .design_to_motion import compile_storyboard, sample_frame, require

MAX_BYTES = 512 * 1024 * 1024


def preflight(project, video=False, segmented=False):
    w, h = (project["canvas"][k] for k in ("width", "height"))
    frames = project["durationFrames"]
    require(all(l["asset"] is None for s in project["states"]
                for l in s["layers"].values()), "media assets are not supported yet")
    if video:
        require(w % 2 == h % 2 == 0 and w*h <= 1920*1080,
                "MP4 requires even dimensions up to Full HD pixel count")
        require((1<=project["fps"]<=60 and frames<=project["fps"]*60 and w*h*3*project["fps"]<=MAX_BYTES) if segmented else (frames <= 1800 and w*h*3*frames <= MAX_BYTES),
                "render exceeds offline resource budget")
    return w, h, frames


def svg_frame(project, frame):
    w, h, _ = preflight(project)
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">']
    for l in sample_frame(project, frame):
        x, y, a, b = (l[k] for k in ("x", "y", "width", "height"))
        angle = l["rotation"] % 360
        color = project["tokens"][l["token"]]
        lines.append(f'<rect x="{x}" y="{y}" width="{a}" height="{b}" fill="{color}" '
                     f'opacity="{l["opacity"]}" transform="rotate({angle} {x+a/2} {y+b/2})"/>')
    return "\n".join(lines + ["</svg>"]) + "\n"


def raster_frame(project, frame, background=None):
    from PIL import Image, ImageDraw
    w, h = (project["canvas"][k] for k in ("width", "height"))
    base = background.convert("RGBA") if background is not None else Image.new("RGBA", (w, h), (0, 0, 0, 255))
    require(base.size == (w, h), "background dimensions mismatch")
    for l in sample_frame(project, frame):
        if l["opacity"] == 0:
            continue
        x, y, a, b = (l[k] for k in ("x", "y", "width", "height"))
        cx, cy = x+a/2, y+b/2
        angle = math.radians(l["rotation"] % 360)
        c, s = math.cos(angle), math.sin(angle)
        corners = [(cx+u*c-v*s, cy+u*s+v*c)
                   for u,v in ((-a/2,-b/2),(a/2,-b/2),(a/2,b/2),(-a/2,b/2))]
        # Crop the temporary compositing layer to its visible bounding box.
        left = max(0, math.floor(min(p[0] for p in corners)))
        top = max(0, math.floor(min(p[1] for p in corners)))
        right = min(w, math.ceil(max(p[0] for p in corners)))
        bottom = min(h, math.ceil(max(p[1] for p in corners)))
        if right <= left or bottom <= top:
            continue
        tile = Image.new("RGBA", (right-left, bottom-top))
        color = project["tokens"][l["token"]].lstrip("#")
        rgba = tuple(int(color[i:i+2],16) for i in (0,2,4)) + (round(l["opacity"]*255),)
        ImageDraw.Draw(tile).polygon([(px-left,py-top) for px,py in corners],fill=rgba)
        base.alpha_composite(tile, (left,top))
    return base.convert("RGB")


def verify_video(path, project, ffprobe, segmented=False):
    result = subprocess.run([ffprobe, "-v", "error", "-count_frames",
        "-select_streams", "v:0", "-show_entries",
        "stream=codec_name,width,height,avg_frame_rate,nb_read_frames,pix_fmt",
        "-of", "json", str(path)], capture_output=True, check=True, timeout=60)
    stream = json.loads(result.stdout)["streams"][0]
    w,h,frames = preflight(project, True, segmented)
    require(stream["codec_name"] == "h264" and stream["pix_fmt"] == "yuv420p"
            and (stream["width"],stream["height"]) == (w,h)
            and int(stream["nb_read_frames"]) == frames, "output metadata mismatch")
    n,d = map(int,stream["avg_frame_rate"].split("/"))
    require(d>0 and n==project["fps"]*d, "output FPS mismatch")
    with path.open("rb") as f:
        digest = hashlib.file_digest(f,"sha256").hexdigest()
    return {"width":w,"height":h,"fps":project["fps"],"frames":frames,
            "durationSeconds":frames/project["fps"],"codec":"h264","sha256":digest,
            "bytes":path.stat().st_size,"audio":False}


def render_mp4(project, destination, frame_renderer=raster_frame):
    w,h,frames = preflight(project, True)
    destination = Path(destination).absolute()
    require(destination.suffix.lower()==".mp4" and not destination.exists()
            and not destination.is_symlink(), "new MP4 destination required")
    ffmpeg,ffprobe = shutil.which("ffmpeg"),shutil.which("ffprobe")
    require(ffmpeg and ffprobe,"FFmpeg and FFprobe required")
    with tempfile.TemporaryDirectory(dir=destination.parent) as folder:
        temp = Path(folder)
        require(shutil.disk_usage(temp).free > w*h*3*frames + 64*1024*1024,
                "insufficient free disk")
        raw, video = temp/"frames.rgb",temp/"output.mp4"
        with raw.open("wb") as f:
            for index in range(frames):
                f.write(frame_renderer(project,index).tobytes())
        with raw.open("rb") as f:
            subprocess.run([ffmpeg,"-nostdin","-hide_banner","-loglevel","error",
                "-f","rawvideo","-pixel_format","rgb24","-video_size",f"{w}x{h}",
                "-framerate",str(project["fps"]),"-i","pipe:0","-an","-c:v","libx264",
                "-threads","2","-preset","fast","-crf","20","-pix_fmt","yuv420p",
                "-movflags","+faststart","-f","mp4",str(video)],
                stdin=f,capture_output=True,check=True,timeout=120)
        report=verify_video(video,project,ffprobe)
        os.link(video,destination)  # atomic no-clobber publication to the requested local path
    return report


def render_segmented(project,destination,frame_renderer=raster_frame):
    """Independent whole-second blocks, absolute timeline, bounded raw staging."""
    w,h,frames=preflight(project,True,True)
    fps=project["fps"]
    step=min(2,MAX_BYTES//(w*h*3*fps))*fps
    destination=Path(destination).absolute()
    require(destination.suffix.lower()==".mp4" and not destination.exists()
            and not destination.is_symlink(),"new MP4 destination required")
    ffmpeg,ffprobe=shutil.which("ffmpeg"),shutil.which("ffprobe")
    require(ffmpeg and ffprobe,"local media tools required")
    with tempfile.TemporaryDirectory(dir=destination.parent) as folder:
        root=Path(folder);names=[]
        for start in range(0,frames,step):
            chunk={**project,"durationFrames":min(step,frames-start)}
            name=f"segment-{start:06d}.mp4"
            render_mp4(chunk,root/name,lambda _,i:frame_renderer(project,start+i))
            names.append(name)
        listing=root/"concat.txt"
        listing.write_text("".join("file '"+name+"'\n" for name in names),encoding="ascii")
        final=root/"assembled.mp4"
        subprocess.run([ffmpeg,"-nostdin","-v","error","-f","concat","-safe","1","-i",
                        str(listing),"-map","0:v:0","-c:v","copy","-movflags","+faststart",str(final)],
                       check=True,capture_output=True,timeout=120)
        report=verify_video(final,project,ffprobe,True)
        report["segments"]=len(names)
        os.link(final,destination)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--frame",type=int,default=0)
    args=parser.parse_args()
    try:
        require(args.input.stat().st_size<=8*1024*1024,"input too large")
        data=json.loads(args.input.read_text(encoding="utf-8"))
        project=compile_storyboard(data.get("storyboard",data))
        if args.output.suffix.lower()==".svg":
            text=svg_frame(project,args.frame)
            with args.output.open("x",encoding="utf-8") as f:
                f.write(text)
        else:
            print(json.dumps(render_mp4(project,args.output),indent=2))
    except (OSError,ValueError,KeyError,TypeError,AttributeError,ImportError,
            OverflowError,subprocess.SubprocessError) as exc:
        parser.exit(2,"render rejected: "+type(exc).__name__+"\n")


if __name__=="__main__":
    main()
