"""Local editorial planning. No fetching, rendering, scheduling or publication."""
import argparse
from datetime import date, timedelta
import json
import math
from pathlib import Path
import re
from urllib.parse import urlsplit

from .editorial_review import revision

FORMATS = {
    "carousel": (1080, 1350, "VMotion"),
    "animated-carousel": (1080, 1350, "VMotion"),
    "vertical-video": (1080, 1920, "VMotion"),
    "long-video": (1920, 1080, "Motion Pro"),
}
COLORS = re.compile(r"^#[0-9a-fA-F]{6}$")
DIGEST = re.compile(r"^[0-9a-f]{64}$")

def nonempty(value):
    return isinstance(value, str) and bool(value.strip())

def brand_errors(profile):
    if not isinstance(profile, dict):
        return ["invalid_brand"]
    errors = [f"missing_{key}" for key in ("name", "audience", "voice", "typography")
              if not nonempty(profile.get(key))]
    palette = profile.get("palette")
    if not isinstance(palette, list) or not 2 <= len(palette) <= 8 or any(
        not isinstance(c, str) or not COLORS.fullmatch(c) for c in palette
    ):
        errors.append("invalid_palette")
    refs = profile.get("reference_hashes")
    if not isinstance(refs, list) or not refs or any(
        not isinstance(x, str) or not DIGEST.fullmatch(x) for x in refs
    ):
        errors.append("unverified_references")
    return errors

def rank_topics(candidates):
    """Rank only supplied evidence; never claim a live trend."""
    result = []
    seen = set()
    for item in candidates:
        if not isinstance(item, dict):
            raise ValueError("invalid_candidate")
        topic = item.get("topic")
        if not nonempty(topic):
            raise ValueError("missing_topic")
        key = " ".join(topic.lower().split())
        if key in seen:
            continue
        source = item.get("source")
        if not nonempty(source):
            raise ValueError("missing_source")
        parsed = urlsplit(source)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("invalid_source")
        if item.get("rights") != "reviewed":
            raise ValueError("source_rights_not_reviewed")
        try:
            date.fromisoformat(item["observed_on"])
        except (KeyError, TypeError, ValueError):
            raise ValueError("invalid_observed_on") from None
        vals = [item.get(k) for k in ("relevance", "evidence", "originality")]
        if any(type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 5 for v in vals):
            raise ValueError("invalid_score")
        score = round(vals[0]*0.5 + vals[1]*0.3 + vals[2]*0.2, 3)
        result.append({**item, "score": score})
        seen.add(key)
    return sorted(result, key=lambda x: (-x["score"], x["topic"]))

def plan(profile, topics, start, formats):
    if brand_errors(profile):
        raise ValueError("invalid_brand_profile")
    if not isinstance(formats, list) or not formats or len(formats) > 14 or any(
        not isinstance(f, str) or f not in FORMATS for f in formats
    ):
        raise ValueError("invalid_formats")
    if not isinstance(topics, list) or len(topics) > 1000:
        raise ValueError("invalid_topics")
    day = date.fromisoformat(start)
    ranked = rank_topics(topics)
    if len(ranked) < len(formats):
        raise ValueError("insufficient_distinct_topics")
    jobs = []
    for index, fmt in enumerate(formats):
        topic = ranked[index]
        width, height, renderer = FORMATS[fmt]
        payload = {"format": fmt, "brief": topic["topic"],
                   "audience": profile["audience"], "brand_profile": revision(profile),
                   "destination": "local-preview", "source": topic["source"],
                   "source_observed_on": topic["observed_on"],
                   "visual_reference_hashes": profile["reference_hashes"],
                   "width": width, "height": height}
        jobs.append({"job_id": revision(payload), "content": payload,
                     "planned_on": (day + timedelta(days=index)).isoformat(),
                     "renderer_hint": renderer, "status": "draft",
                     "dispatch": "not_authorized", "cost_ceiling": 0})
    return {"schema": 1, "jobs": jobs, "network_used": False,
            "publication": "not_authorized", "evidence_authenticity": "not_verified"}

def performance(rows):
    """Rank observed engagement rates, without mixing missing/zero denominators."""
    if not isinstance(rows, list):
        raise ValueError("invalid_metrics")
    out = []
    for row in rows:
        if not isinstance(row, dict) or not nonempty(row.get("job_id")):
            raise ValueError("invalid_metric_row")
        reach, saves, shares = (row.get(k) for k in ("reach", "saves", "shares"))
        if any(type(v) is not int or v < 0 for v in (reach, saves, shares)):
            raise ValueError("invalid_metric")
        out.append({"job_id": row["job_id"], "reach": reach,
                    "save_share_per_reach": round((saves + shares)/reach, 6) if reach else None})
    return sorted(out, key=lambda r: (r["save_share_per_reach"] is None,
                                     -(r["save_share_per_reach"] or 0), r["job_id"]))

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("plan", "performance"))
    parser.add_argument("input", type=Path)
    args = parser.parse_args(argv)
    try:
        with args.input.open("rb") as handle:
            raw = handle.read(1024*1024 + 1)
        if len(raw) > 1024*1024:
            raise ValueError("input_too_large")
        data = json.loads(raw)
        if args.operation == "plan":
            out = plan(data["brand"], data["topics"], data["start"], data["formats"])
        else:
            out = {"metrics": performance(data["metrics"]), "source": "supplied_data",
                   "evidence_authenticity": "not_verified"}
        print(json.dumps(out, indent=2, ensure_ascii=True, allow_nan=False))
        return 0
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        print(json.dumps({"decision": "NO-GO", "error_type": type(exc).__name__}))
        return 1