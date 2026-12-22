"""Compile a private schema-1 storyboard into frame ranges and plain SRT."""
import argparse
import hashlib
import json
from pathlib import Path
import unicodedata

from . import creative_validator as schema


def stamp(frame, fps):
    # Absolute frame rounding avoids accumulation across cuts.
    ms = (frame * 1000 + fps // 2) // fps
    minutes, ms = divmod(ms, 60000)
    hours, minutes = divmod(minutes, 60)
    seconds, ms = divmod(ms, 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02},{ms:03}"


def compile_plan(project, chunk_seconds=5):
    if schema.evaluate(project)["decision"] != "STRUCTURE_PASS":
        raise ValueError("invalid storyboard, run creative-validate")
    if not schema.integer(chunk_seconds, 1, 60):
        raise ValueError("expected 1 to 60 seconds per chunk")
    fps = project["fps"]
    step = fps * chunk_seconds
    samples, jobs, captions, inserts = set(), [], [], []
    for scene in project["scenes"]:
        start, end = scene["start"], scene["end"]
        samples.update([start, (start + end) // 2, end - 1])
        samples.update(start + key["frame"] for key in scene["camera"])
        engine = "vintage" if scene["id"].startswith("vintage-") else "board"
        if engine == "vintage":
            inserts.append([start, end])
        for frame in range(start, end, step):
            jobs.append(dict(scene=scene["id"], engine=engine, start=frame,
                             end=min(frame + step, end)))
        for cue in scene["captions"]:
            a, b = start + cue["start"], start + cue["end"]
            text = cue["text"].strip()
            lines = text.split("\n")
            if (len(lines) > 2 or any(not line.strip() or len(line) > 48 for line in lines)
                    or "-->" in text or any(c in "<>" or
                    (c != "\n" and unicodedata.category(c) in {"Cc", "Cf", "Cs", "Zl", "Zp"})
                    for c in text)):
                raise ValueError("expected one or two plain caption lines, up to 48 characters each")
            samples.add((a+b)//2)
            captions.append(f"{len(captions)+1}\n{stamp(a, fps)} --> {stamp(b, fps)}\n{text}\n\n")
    wire = json.dumps(project, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    plan = {"version": 1, "project_sha256": hashlib.sha256(wire.encode()).hexdigest(),
            "fps": fps, "frames": project["duration_frames"], "width": project["width"],
            "height": project["height"], "jobs": jobs, "inserts": inserts,
            "review_frames": sorted(samples), "render_verified": False}
    return plan, "".join(captions)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project")
    p.add_argument("output", type=Path)
    p.add_argument("--chunk-seconds", type=int, default=5)
    args = p.parse_args(argv)
    try:
        plan, srt = compile_plan(schema.load_project(args.project), args.chunk_seconds)
        args.output.mkdir(mode=0o700)
        for name, content in (("plan.json", json.dumps(plan, indent=2)), ("captions.srt", srt)):
            with (args.output / name).open("x", encoding="utf-8", newline="\n") as f:
                f.write(content)
    except (OSError, ValueError, RecursionError, OverflowError) as exc:
        p.error(str(exc))
    print(json.dumps({"jobs": len(plan["jobs"]), "render_verified": False}))
    return 0
