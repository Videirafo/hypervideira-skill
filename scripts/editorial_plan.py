"""Offline editorial cut-list validation; no rendering or asset access."""
import argparse
import json
from pathlib import Path
import re

ID = re.compile(r"[A-Za-z0-9_-]{1,64}")

def require(condition, message):
    if not condition:
        raise ValueError(message)

def integer(value, low, high):
    require(type(value) is int and low <= value <= high, "invalid frame value")
    return value

def identifier(value):
    require(isinstance(value, str) and ID.fullmatch(value), "invalid identifier")
    return value

def validate(plan):
    require(isinstance(plan, dict) and type(plan.get("schema")) is int
            and plan["schema"] == 1, "invalid schema")
    fps = integer(plan.get("fps"), 1, 120)
    total = integer(plan.get("durationFrames"), 1, 120 * 60 * 60)
    assets = plan.get("assets")
    require(isinstance(assets, list) and 0 < len(assets) <= 2000, "invalid assets")
    registry = {}
    for asset in assets:
        require(isinstance(asset, dict), "invalid asset")
        key = identifier(asset.get("id"))
        require(key not in registry, "duplicate asset")
        kind = asset.get("kind")
        require(kind in ("video", "audio"), "invalid asset kind")
        registry[key] = (kind, integer(asset.get("durationFrames"), 1, 120 * 60 * 60))
    def intervals(items, kind):
        require(isinstance(items, list) and len(items) <= 4000, "invalid interval list")
        result = []
        for cue in items:
            require(isinstance(cue, dict), "invalid interval")
            asset_id = identifier(cue.get("asset"))
            require(asset_id in registry, "unknown asset")
            asset_kind, asset_length = registry[asset_id]
            require(asset_kind == kind, "wrong asset kind")
            start = integer(cue.get("start"), 0, total - 1)
            end = integer(cue.get("end"), start + 1, total)
            source = integer(cue.get("sourceStart"), 0, asset_length - 1)
            require(source + end - start <= asset_length, "source out of bounds")
            if kind == "audio":
                identifier(cue.get("speaker"))
            result.append((start, end))
        return sorted(result)
    video = intervals(plan.get("videoCuts"), "video")
    dialogue = intervals(plan.get("dialogue", []), "audio")
    cursor = 0
    for start, end in video:
        require(start == cursor, "video gap or overlap")
        cursor = end
    require(cursor == total, "incomplete video coverage")
    cursor = 0
    for start, end in dialogue:
        require(start >= cursor, "dialogue overlap")
        cursor = end
    return {"valid": True, "frames": total, "fps": fps, "videoCuts": len(video),
            "dialogueCues": len(dialogue), "rendered": False, "mediaVerified": False}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    args = parser.parse_args(argv)
    try:
        require(args.plan.is_file() and args.plan.stat().st_size <= 2 * 1024 * 1024,
                "invalid plan file")
        result = validate(json.loads(args.plan.read_text(encoding="utf-8")))
    except (OSError, ValueError, UnicodeError) as exc:
        parser.exit(2, f"Invalid editorial plan: {exc}\n")
    print(json.dumps(result))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
