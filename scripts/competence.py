"""Offline, advisory competency contracts; no external execution or authorization."""
import argparse
import json
import math
import re
from pathlib import Path

MATERIALS = {
    "paper": {"fold", "crease"}, "mosaic": {"tile_shift", "tile_flip"},
    "quilling": {"coil", "curl"}, "enamel": {"bounded_flow"},
    "embroidery": {"stitch"}, "wood": {"inlay_slide"},
    "glass": {"smooth_deform", "refraction"}, "neon": {"segment_switch"},
    "ceramic": {"seam_motion"},
}
SAAS_GATES = ("spec", "tenant_isolation", "invitation_expiry", "authorization",
              "billing_sandbox", "webhook_replay", "restore", "rollback", "mobile")
KINDS = ("saas", "character", "material", "technical", "camera", "campaign", "voice", "knowledge")
SHA = re.compile(r"[a-f0-9]{64}")

def nonempty(x):
    return isinstance(x, str) and 0 < len(x.strip()) <= 2000

def digest(x):
    return isinstance(x, str) and SHA.fullmatch(x) is not None

def number(x):
    return type(x) in (float, int) and math.isfinite(x)

def check(kind, data):
    if kind not in KINDS or not isinstance(data, dict):
        return ["Unknown kind or invalid object"]
    errors = []
    def require(condition, message):
        if not condition:
            errors.append(message)
    require(type(data.get("schema")) is int and data["schema"] == 1, "schema must be 1")
    if kind == "saas":
        evidence = data.get("evidence")
        require(isinstance(evidence, dict), "evidence object required")
        if isinstance(evidence, dict):
            for gate in SAAS_GATES:
                require(digest(evidence.get(gate)), "missing evidence digest: " + gate)
        require(digest(data.get("revision")), "revision SHA-256 required")
        require(data.get("real_charges") is False, "real charges prohibited in offline contract")
    elif kind == "character":
        ref = data.get("reference")
        require(digest(ref), "approved reference digest required")
        invariants = data.get("invariants")
        require(isinstance(invariants, list) and len(invariants) >= 3 and all(nonempty(x) for x in invariants), "at least three identity invariants required")
        views = data.get("views")
        require(isinstance(views, dict) and all(digest(views.get(v)) for v in ("front", "side", "back")), "three view digests required")
        shots = data.get("shots")
        require(isinstance(shots, list) and bool(shots) and all(isinstance(s, dict) and s.get("reference") == ref and nonempty(s.get("id")) for s in shots), "shot identity references must match")
    elif kind == "material":
        material = data.get("material")
        moves = data.get("motion")
        require(isinstance(material, str) and material in MATERIALS, "unknown material")
        require(isinstance(moves, list) and bool(moves) and isinstance(material, str) and all(isinstance(m, str) and m in MATERIALS.get(material, set()) for m in moves), "incompatible material motion")
        require(digest(data.get("start")) and digest(data.get("end")), "start and end frame digests required")
    elif kind == "technical":
        require(data.get("mode") in ("synthetic", "verified"), "data provenance mode required")
        require(nonempty(data.get("label")), "educational or provenance label required")
        if data.get("mode") == "synthetic":
            require(data.get("clinical_use") is False, "synthetic visuals cannot be clinical evidence")
        else:
            require(digest(data.get("source")), "verified source digest required")
        duration = data.get("frames")
        stages = data.get("stages")
        valid = type(duration) is int and 0 < duration <= 108000 and isinstance(stages, list) and bool(stages)
        if valid:
            cursor = 0
            for stage in stages:
                if not isinstance(stage, dict) or type(stage.get("start")) is not int or type(stage.get("end")) is not int or stage["start"] != cursor or not cursor < stage["end"] <= duration or not nonempty(stage.get("name")):
                    valid = False
                    break
                cursor = stage["end"]
            valid = valid and cursor == duration
        require(valid, "stages must cover contiguous ordered frames")
    elif kind == "camera":
        require(data.get("transport") == "offline" and data.get("remote_execution") is False, "offline poses only")
        poses = data.get("poses")
        valid = isinstance(poses, list) and 1 <= len(poses) <= 10000
        last = -1
        if valid:
            for pose in poses:
                if not isinstance(pose, dict):
                    valid = False
                    break
                t, pos, quat = pose.get("ms"), pose.get("position"), pose.get("quaternion")
                if not (type(t) is int and last < t <= 3600000 and isinstance(pos, list) and len(pos) == 3 and all(number(x) and abs(x) <= 10000 for x in pos) and isinstance(quat, list) and len(quat) == 4 and all(number(x) and abs(x) <= 1 for x in quat) and abs(sum(x*x for x in quat)-1) <= 0.001):
                    valid = False
                    break
                last = t
        require(valid, "invalid or nonmonotonic pose track")
    elif kind == "campaign":
        hooks = data.get("hooks")
        require(isinstance(hooks, list) and 3 <= len(hooks) <= 5 and all(nonempty(h) and len(h.split()) <= 15 for h in hooks) and len(set(hooks)) == len(hooks), "3–5 distinct concise hooks required")
        for key in ("body", "cta", "hypothesis", "metric"):
            require(nonempty(data.get(key)), "missing " + key)
        require(data.get("rights_reviewed") is True and data.get("claims_reviewed") is True, "rights and claims review required")
        require(data.get("publish") is False, "offline only")
    elif kind == "voice":
        require(data.get("mode") == "simulation", "simulation only")
        require(all(data.get(k) is False for k in ("network", "real_call", "recording", "spending")), "external effects prohibited")
        events = data.get("events")
        require(events in (["start", "consent", "dialog", "end"], ["start", "declined", "end"], ["start", "consent", "handoff", "end"], ["start", "failed", "end"]), "unsupported simulated call lifecycle")
    elif kind == "knowledge":
        for key in ("competency", "purpose", "limitation"):
            require(nonempty(data.get(key)), "missing " + key)
        require(digest(data.get("source")), "source digest required")
        require(data.get("reviewed") is True and data.get("private_data") is False, "reviewed sanitized record required")
    return errors

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=KINDS)
    parser.add_argument("file", type=Path)
    args = parser.parse_args(argv)
    try:
        with args.file.open("rb") as source:
            raw = source.read(262145)
        if len(raw) > 262144:
            raise ValueError("input limit")
        errors = check(args.kind, json.loads(raw))
    except (OSError, ValueError, OverflowError, RecursionError):
        errors = ["invalid or oversized input"]
    print(json.dumps({"contract_valid": not errors, "errors": errors, "runtime_verified": False, "external_execution": False}, ensure_ascii=True))
    return int(bool(errors))
