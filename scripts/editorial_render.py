"""Assemble a bounded local editorial plan without changing source files."""
import argparse
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import wave

from .editorial_plan import integer, require, validate

RATE = 48000
MAX_SOURCE_BYTES = 512 * 1024 * 1024
VIDEO_SUFFIXES = {".mp4", ".mov", ".mkv", ".webm"}
AUDIO_SUFFIXES = VIDEO_SUFFIXES | {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg"}

def local_media(root, value, kind):
    require(isinstance(value, str) and bool(value.strip()), "missing media path")
    rel = Path(value)
    require(not rel.is_absolute() and not rel.drive and ".." not in rel.parts,
            "media must be inside the source directory")
    candidate = root / rel
    require(candidate.resolve().is_relative_to(root), "media escapes source directory")
    require(not any((root / Path(*rel.parts[:i])).is_symlink()
                    for i in range(1, len(rel.parts) + 1)), "symlinked media rejected")
    require(candidate.is_file() and 0 < candidate.stat().st_size <= MAX_SOURCE_BYTES,
            "missing or oversized media")
    require(candidate.suffix.lower() in (VIDEO_SUFFIXES if kind == "video" else AUDIO_SUFFIXES),
            "unsupported media format")
    return candidate

def execute(args, cwd=None):
    return subprocess.run(args, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True,
                          check=True, timeout=120).stdout

def probe(ffprobe, path, count=False):
    args = [ffprobe, "-v", "error", "-protocol_whitelist", "file,pipe"]
    if count:
        args += ["-count_frames"]
    return json.loads(execute(args + ["-show_streams", "-show_format", "-of", "json", str(path)]))

def samples(frame, fps):
    return round(Fraction(frame * RATE, fps))

def render(plan, source_dir, output):
    meta = validate(plan)
    fps, frames = meta["fps"], meta["frames"]
    width, height = (integer(plan.get(k), 2, 1920) for k in ("width", "height"))
    require(width % 2 == height % 2 == 0 and width * height <= 1920 * 1080,
            "even dimensions up to Full HD pixel count required")
    require(fps <= 60 and frames <= 3600 and frames <= fps * 120,
            "render exceeds offline duration budget")
    require(len(plan["videoCuts"]) <= 100 and len(plan.get("dialogue", [])) <= 100
            and len(plan["assets"]) <= 100, "render exceeds asset budget")
    root, output = Path(source_dir).resolve(strict=True), Path(output).absolute()
    require(root.is_dir() and output.parent.is_dir() and output.suffix.lower() == ".mp4"
            and not output.exists() and not output.is_symlink(), "new MP4 destination required")
    ffmpeg, ffprobe = shutil.which("ffmpeg"), shutil.which("ffprobe")
    require(ffmpeg and ffprobe, "FFmpeg and FFprobe required")
    media = {a["id"]: local_media(root, a.get("path"), a["kind"]) for a in plan["assets"]}
    require(sum(p.stat().st_size for p in set(media.values())) <= 2 * MAX_SOURCE_BYTES,
            "source byte budget exceeded")
    require(shutil.disk_usage(output.parent).free >= 256 * 1024 * 1024, "insufficient free disk")
    base = [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-xerror",
            "-filter_threads", "2", "-threads", "2"]
    def source(path):
        return ["-protocol_whitelist", "file,pipe", "-i", str(path)]
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        temp = Path(tmp)
        names = []
        for i, cut in enumerate(sorted(plan["videoCuts"], key=lambda c: c["start"])):
            length = cut["end"] - cut["start"]
            start = cut["sourceStart"]
            name = f"part-{i:03}.mp4"
            target = temp / name
            filters = (f"fps={fps},trim=start_frame={start}:end_frame={start+length},"
                       "setpts=PTS-STARTPTS,"
                       f"scale={width}:{height}:force_original_aspect_ratio=decrease:"
                       "force_divisible_by=2,"
                       f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p")
            execute(base + source(media[cut["asset"]]) + ["-map", "0:v:0", "-an",
                    "-vf", filters, "-frames:v", str(length), "-c:v", "libx264",
                    "-preset", "veryfast", "-crf", "20", "-threads", "2", "-bf", "0",
                    "-video_track_timescale", str(fps * 1000), str(target)])
            stream = probe(ffprobe, target, True)["streams"][0]
            require(int(stream["nb_read_frames"]) == length, "video cut shorter than plan")
            names.append("file '" + name + "'")
        concat = temp / "cuts.txt"
        concat.write_text("\n".join(names) + "\n", encoding="ascii")
        voice = temp / "voice.wav"
        with wave.open(str(voice), "wb") as wav:
            wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            cursor = 0
            for cue in sorted(plan.get("dialogue", []), key=lambda c: c["start"]):
                start, end = (samples(cue[k], fps) for k in ("start", "end"))
                n = end - start
                offset = samples(cue["sourceStart"], fps)
                data = execute(base + source(media[cue["asset"]]) + [
                    "-map", "0:a:0", "-vn", "-af",
                    f"aresample={RATE},atrim=start_sample={offset}:end_sample={offset+n},asetpts=PTS-STARTPTS",
                    "-ac", "1", "-ar", str(RATE), "-f", "s16le", "pipe:1"])
                require(len(data) == n * 2, "audio cue shorter than plan")
                wav.writeframesraw(b"\0" * ((start - cursor) * 2))
                wav.writeframesraw(data)
                cursor = end
            wav.writeframesraw(b"\0" * ((samples(frames, fps) - cursor) * 2))
        staged = temp / "delivery.mp4"
        execute(base + ["-f", "concat", "-safe", "1", "-i", str(concat)] +
                source(voice) + ["-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                "-c:a", "aac", "-ar", str(RATE), "-movflags", "+faststart", str(staged)])
        info = probe(ffprobe, staged, True)
        video = next(s for s in info["streams"] if s["codec_type"] == "video")
        audio = next(s for s in info["streams"] if s["codec_type"] == "audio")
        require(video["codec_name"] == "h264" and video["pix_fmt"] == "yuv420p"
                and (video["width"], video["height"]) == (width, height)
                and int(video["nb_read_frames"]) == frames
                and Fraction(video["avg_frame_rate"]) == fps, "video metadata mismatch")
        require(audio["codec_name"] == "aac" and int(audio["sample_rate"]) == RATE
                and abs(float(audio["duration"]) - frames / fps) <= 1 / fps + .03,
                "audio duration or format mismatch")
        execute(base + source(staged) + ["-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-"])
        with staged.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        size = staged.stat().st_size
        os.link(staged, output)
    return {**meta, "rendered": True, "mediaVerified": True, "width": width,
            "height": height, "durationSeconds": frames / fps, "bytes": size,
            "sha256": digest, "editorialReviewPassed": False}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        require(args.plan.stat().st_size <= 2 * 1024 * 1024, "plan too large")
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
        print(json.dumps(render(plan, args.plan.parent, args.output), indent=2))
    except (OSError, ValueError, KeyError, TypeError, StopIteration, subprocess.SubprocessError) as exc:
        parser.exit(2, "editorial render rejected: " + type(exc).__name__ + "\n")

if __name__ == "__main__":
    main()
