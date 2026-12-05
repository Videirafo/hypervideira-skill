"""Remap reviewed source transcript segments to an editorial dialogue timeline."""
import argparse
import json
from pathlib import Path
from fractions import Fraction
from .editorial_plan import validate, require, integer, identifier

def remap(plan, segments):
    info = validate(plan)
    assets = {a["id"]: a for a in plan["assets"]}
    require(isinstance(segments, list) and len(segments) <= 10000, "invalid segments")
    by_asset = {}
    for seg in segments:
        require(isinstance(seg, dict), "invalid segment")
        asset = identifier(seg.get("asset"))
        require(asset in assets and assets[asset]["kind"] == "audio", "unknown audio asset")
        start = integer(seg.get("start"), 0, assets[asset]["durationFrames"] - 1)
        end = integer(seg.get("end"), start + 1, assets[asset]["durationFrames"])
        text = seg.get("text")
        require(isinstance(text, str) and 0 < len(text.strip()) <= 400 and
                all(ord(c) >= 32 or c == "\n" for c in text) and
                "\n\n" not in text and "-->" not in text, "invalid caption text")
        by_asset.setdefault(asset, []).append((start, end, text.strip()))
    for items in by_asset.values():
        items.sort()
        require(all(a[1] <= b[0] for a,b in zip(items,items[1:])), "overlapping source captions")
    result = []
    for cue in sorted(plan.get("dialogue", []), key=lambda c:c["start"]):
        start = cue["sourceStart"]
        end = start + cue["end"] - cue["start"]
        for a,b,text in by_asset.get(cue["asset"], []):
            if a >= end or b <= start:
                continue
            require(a >= start and b <= end, "cut intersects a transcript segment; review timing")
            result.append({"start": cue["start"] + a - start, "end": cue["start"] + b - start,
                           "speaker": cue["speaker"], "text": text})
    result.sort(key=lambda x:x["start"])
    return info["fps"], result

def timestamp(frame, fps, separator):
    ms = round(Fraction(frame * 1000, fps))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02}{separator}{ms:03}"

def serialize(fps, cues, fmt):
    require(fmt in ("srt", "vtt"), "invalid format")
    lines = ["WEBVTT\n"] if fmt == "vtt" else []
    sep = "." if fmt == "vtt" else ","
    for i,c in enumerate(cues,1):
        text = c["text"].replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
        lines.append(f"{i}\n{timestamp(c['start'],fps,sep)} --> {timestamp(c['end'],fps,sep)}\n{text}\n")
    return "\n".join(lines)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path)
    parser.add_argument("segments",type=Path)
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    try:
        require(all(p.stat().st_size <= 2*1024*1024 for p in (args.plan,args.segments)), "input too large")
        fps,cues = remap(json.loads(args.plan.read_text(encoding="utf-8")),
                         json.loads(args.segments.read_text(encoding="utf-8")))
        content = serialize(fps,cues,args.output.suffix.lower().lstrip("."))
        with args.output.open("x",encoding="utf-8") as f:
            f.write(content)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.exit(2,"caption export rejected: "+str(exc)+"\n")
    print(json.dumps({"cues":len(cues),"alignmentVerified":False,"editorialReviewPassed":False}))

if __name__ == "__main__":
    main()
