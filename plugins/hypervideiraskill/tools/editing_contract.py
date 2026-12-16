"""Original offline EDL and caption visibility preflight; no rendering or installation."""
import argparse
import hashlib
import json
from pathlib import Path

PROFILES = ("editorial", "glass-hud", "theatrical")
SCENE_TYPES = ("camera", "hud", "canvas", "demo", "split", "impact")
STAGES = ("prepare", "cuts", "storyboard", "assets", "motion", "camera", "sound", "review")

def integer(value, low, high):
    return type(value) is int and low <= value <= high

def interval(item, bound):
    return (isinstance(item, dict) and integer(item.get("start"), 0, bound-1)
            and integer(item.get("end"), 1, bound) and item["start"] < item["end"])

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
        separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()

def exact(item, fields):
    return isinstance(item, dict) and set(item) == set(fields.split())

def preflight(plan):
    if not exact(plan, "schema fps source_frames profile keep scenes captions lettering"):
        raise ValueError("Invalid editing contract fields")
    if type(plan["schema"]) is not int or plan["schema"] != 1:
        raise ValueError("Unsupported schema")
    fps, source = plan["fps"], plan["source_frames"]
    if not integer(fps, 1, 60) or not integer(source, 1, fps*3600) or plan["profile"] not in PROFILES:
        raise ValueError("Invalid format or profile")
    for key in ("keep", "scenes", "captions", "lettering"):
        if not isinstance(plan[key], list) or len(plan[key]) > 2000:
            raise ValueError("Invalid or oversized collection")
    if not plan["keep"] or not plan["scenes"]:
        raise ValueError("Empty edit")
    # Half-open frame intervals avoid cumulative rounding errors.
    output, previous, mapping = 0, 0, []
    for part in plan["keep"]:
        if not exact(part, "start end") or not interval(part, source) or part["start"] < previous:
            raise ValueError("Overlapping or unordered source intervals")
        length = part["end"]-part["start"]
        mapping.append({"source_start":part["start"],"source_end":part["end"],
                        "output_start":output,"output_end":output+length})
        output += length
        previous = part["end"]
    cursor = 0
    for scene in plan["scenes"]:
        if (not exact(scene, "start end type") or not interval(scene, output)
            or scene["start"] != cursor or scene["type"] not in SCENE_TYPES):
            raise ValueError("Invalid scene coverage")
        cursor = scene["end"]
    if cursor != output:
        raise ValueError("Incomplete scene coverage")
    letters = []
    previous = 0
    for item in plan["lettering"]:
        if (not exact(item, "start end equivalent_caption") or not interval(item, output)
            or item["start"] < previous or type(item["equivalent_caption"]) is not bool):
            raise ValueError("Invalid lettering interval")
        previous = item["end"]
        if item["equivalent_caption"]:
            letters.append((item["start"],item["end"]))
    # Preserve spoken meaning: only suppress captions where an approved equivalent exists.
    visible = []
    previous = 0
    for caption in plan["captions"]:
        if not exact(caption, "start end") or not interval(caption, output) or caption["start"] < previous:
            raise ValueError("Invalid caption interval")
        previous = caption["end"]
        spans = [(caption["start"],caption["end"])]
        for left,right in letters:
            next_spans = []
            for a,b in spans:
                if right <= a or left >= b:
                    next_spans.append((a,b))
                else:
                    if a < left: next_spans.append((a,left))
                    if right < b: next_spans.append((right,b))
            spans = next_spans
        visible.extend({"start":a,"end":b} for a,b in spans)
    return {"decision":"STRUCTURE_PASS","revision":digest(plan),"frames":output,
            "removed_frames":source-output,"mapping":mapping,"visible_captions":visible,
            "stages":[{"stage":stage,"status":"pending_evidence"} for stage in STAGES],
            "meaning_equivalence":"declared_not_verified","media_verified":False,
            "render_authorized":False,"publication_authorized":False}

def unique(pairs):
    result = {}
    for key,value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key]=value
    return result

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path)
    args=parser.parse_args(argv)
    try:
        with args.plan.open("rb") as handle:
            raw=handle.read(1024*1024+1)
        if len(raw)>1024*1024: raise ValueError("Oversized input")
        result=preflight(json.loads(raw,object_pairs_hook=unique))
    except (ValueError,OSError,TypeError,RecursionError):
        parser.exit(2,"Editing contract refused.\n")
    print(json.dumps(result,indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
