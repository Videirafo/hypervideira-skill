"""Offline structural preflight for a versioned audiovisual interchange contract."""
import argparse
import json
import re
from pathlib import Path

MAX_BYTES = 1024 * 1024
ID = re.compile(r"[A-Za-z0-9_-]{1,64}")
SEGMENT = re.compile(r"[A-Za-z0-9_.-]{1,128}")
KINDS = ("image", "video", "audio", "character", "background")

def integer(value, low, high):
    return type(value) is int and low <= value <= high

def identifier(value):
    return isinstance(value, str) and ID.fullmatch(value) is not None

def safe_path(value):
    if not isinstance(value, str) or len(value) > 512:
        return False
    parts = value.split("/")
    return bool(parts) and all(SEGMENT.fullmatch(p) and p not in (".", "..")
                               and not p.endswith(".") and
                               p.split(".")[0].upper() not in
                               {"CON", "PRN", "AUX", "NUL", *("COM"+str(i) for i in range(1,10)),
                                *("LPT"+str(i) for i in range(1,10))}
                               for p in parts)

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result

def reject_constant(value):
    raise ValueError("Non-finite JSON number")

def load_project(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Input exceeds size limit")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                      parse_constant=reject_constant)

def evaluate(project):
    errors = []
    def error(at, code):
        if len(errors) < 100:
            errors.append({"at": at, "code": code})
    def obj(value, required, at):
        if not isinstance(value, dict) or set(value) != set(required.split()):
            error(at, "INVALID_FIELDS")
            return False
        return True
    def array(value, limit, at, minimum=0):
        if not isinstance(value, list) or not minimum <= len(value) <= limit:
            error(at, "INVALID_ARRAY")
            return []
        return value
    def interval(item, duration, at):
        start, end = item["start"], item["end"]
        if not integer(start, 0, duration-1) or not integer(end, 1, duration) or start >= end:
            error(at, "INVALID_INTERVAL")
            return False
        return True
    def distinct(value, seen, at):
        if not identifier(value) or value in seen:
            error(at, "INVALID_OR_DUPLICATE_ID")
            return False
        seen.add(value)
        return True
    def reference(value, kinds, at):
        if not identifier(value) or assets.get(value) not in kinds:
            error(at, "INVALID_ASSET_REFERENCE")
    assets = {}
    if obj(project, "schema fps width height duration_frames assets scenes", "$"):
        if type(project["schema"]) is not int or project["schema"] != 1:
            error("$.schema", "UNSUPPORTED_SCHEMA")
        fps = project["fps"]
        if not integer(fps, 1, 60):
            error("$.fps", "INVALID_FPS")
        for key in ("width", "height"):
            if not integer(project[key], 16, 4096):
                error("$."+key, "INVALID_DIMENSION")
        duration = project["duration_frames"]
        if not integer(duration, 1, 216000):
            error("$.duration_frames", "INVALID_DURATION")
            duration = 0
        elif integer(fps, 1, 60) and duration > fps * 3600:
            error("$.duration_frames", "DURATION_LIMIT")
        seen_assets = set()
        for i, asset in enumerate(array(project["assets"], 2000, "$.assets")):
            at = "$.assets[%d]" % i
            if not obj(asset, "id kind path license", at):
                continue
            valid_id = distinct(asset["id"], seen_assets, at+".id")
            if asset["kind"] not in KINDS:
                error(at+".kind", "INVALID_KIND")
            elif valid_id:
                assets[asset["id"]] = asset["kind"]
            if not safe_path(asset["path"]):
                error(at+".path", "UNSAFE_ASSET_PATH")
            if not isinstance(asset["license"], str) or not asset["license"].strip() or len(asset["license"]) > 256:
                error(at+".license", "MISSING_LICENSE_DECLARATION")
        seen_scenes = set()
        cursor = 0
        for i, scene in enumerate(array(project["scenes"], 1000, "$.scenes", 1)):
            at = "$.scenes[%d]" % i
            if not obj(scene, "id start end layers camera audio captions", at):
                continue
            distinct(scene["id"], seen_scenes, at+".id")
            if not interval(scene, duration, at):
                continue
            if scene["start"] != cursor:
                error(at, "SCENE_GAP_OR_OVERLAP")
            cursor = scene["end"]
            length = scene["end"] - scene["start"]
            layer_ids = set()
            for j, layer in enumerate(array(scene["layers"], 128, at+".layers")):
                loc = at+".layers[%d]" % j
                if obj(layer, "id asset start end", loc):
                    distinct(layer["id"], layer_ids, loc+".id")
                    reference(layer["asset"], ("image", "video", "character", "background"), loc+".asset")
                    interval(layer, length, loc)
            previous = -1
            for j, key in enumerate(array(scene["camera"], 1000, at+".camera")):
                loc = at+".camera[%d]" % j
                if not obj(key, "frame x y zoom", loc):
                    continue
                frame = key["frame"]
                if not integer(frame, 0, length-1) or frame <= previous:
                    error(loc+".frame", "KEYFRAME_ORDER_OR_RANGE")
                else:
                    previous = frame
                for field, low, high in (("x", -10000, 10000), ("y", -10000, 10000), ("zoom", .01, 100)):
                    value = key[field]
                    if type(value) not in (int, float) or not low <= value <= high:
                        error(loc+"."+field, "INVALID_CAMERA_VALUE")
            for j, cue in enumerate(array(scene["audio"], 1000, at+".audio")):
                loc = at+".audio[%d]" % j
                if obj(cue, "asset start end role", loc):
                    reference(cue["asset"], ("audio",), loc+".asset")
                    interval(cue, length, loc)
                    if cue["role"] not in ("voice", "music", "sfx"):
                        error(loc+".role", "INVALID_AUDIO_ROLE")
            last_end = 0
            for j, cue in enumerate(array(scene["captions"], 1000, at+".captions")):
                loc = at+".captions[%d]" % j
                if obj(cue, "start end text", loc):
                    if interval(cue, length, loc):
                        if cue["start"] < last_end:
                            error(loc, "CAPTION_OVERLAP_OR_ORDER")
                        last_end = cue["end"]
                    if not isinstance(cue["text"], str) or not cue["text"].strip() or len(cue["text"]) > 500:
                        error(loc+".text", "INVALID_CAPTION")
        if cursor != duration:
            error("$.scenes", "TIMELINE_COVERAGE")
    return {"schema": 1, "decision": "NO-GO" if errors else "STRUCTURE_PASS",
            "errors": errors, "error_limit": 100, "render_verified": False,
            "asset_contents_verified": False, "license_verified": False,
            "sync_verified": False, "automatic_execution": False}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project")
    args = parser.parse_args(argv)
    try:
        report = evaluate(load_project(args.project))
    except (OSError, UnicodeError, ValueError, RecursionError, OverflowError):
        report = evaluate(None)
        report["errors"] = [{"at": "$", "code": "INVALID_OR_UNREADABLE_JSON"}]
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return int(report["decision"] != "STRUCTURE_PASS")

if __name__ == "__main__":
    raise SystemExit(main())
