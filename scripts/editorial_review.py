"""Offline editorial release review. No network, publishing or permission changes."""
import argparse
import hashlib
import json
import re
from pathlib import Path

FORMATS = {"carousel", "animated-carousel", "vertical-video", "long-video"}
REQUIRED_GATES = ("brand", "rights", "media", "captions", "privacy", "cost")
DIGEST = re.compile(r"^[0-9a-f]{64}$")

def revision(content):
    return hashlib.sha256(json.dumps(content, sort_keys=True, ensure_ascii=False,
        separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()

def assess(state):
    blockers = []
    result = {"decision": "NO-GO", "blockers": blockers,
              "external_actions": "not_authorized", "automatic_execution": False,
              "evidence_authenticity": "not_verified"}
    if not isinstance(state, dict) or type(state.get("schema")) is not int or state["schema"] != 1:
        blockers.append("invalid_schema")
        return result
    content = state.get("content")
    if not isinstance(content, dict):
        blockers.append("missing_content")
        return result
    if not isinstance(content.get("format"), str) or content["format"] not in FORMATS:
        blockers.append("invalid_format")
    for field in ("brief", "audience", "brand_profile", "destination"):
        if not isinstance(content.get(field), str) or not content[field].strip():
            blockers.append("missing_" + field)
    assets = content.get("asset_hashes")
    if not isinstance(assets, list) or not assets or any(
        not isinstance(x, str) or not DIGEST.fullmatch(x) for x in assets
    ):
        blockers.append("missing_or_invalid_assets")
    try:
        digest = revision(content)
    except (TypeError, ValueError):
        blockers.append("invalid_content")
        return result
    result["revision"] = digest
    review = state.get("review")
    if not isinstance(review, dict) or review.get("revision") != digest:
        blockers.append("missing_or_stale_review")
        return result
    gates = review.get("gates")
    if not isinstance(gates, dict):
        blockers.append("missing_gates")
        return result
    for name in REQUIRED_GATES:
        gate = gates.get(name)
        if not isinstance(gate, dict) or gate.get("status") != "pass" or not isinstance(
            gate.get("evidence"), str) or not gate["evidence"].strip():
            blockers.append("unverified_" + name)
    if review.get("decision") != "approved":
        blockers.append("human_review_not_approved")
    if not blockers:
        result["decision"] = "READY_FOR_HUMAN_RELEASE_REVIEW"
    return result

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state", type=Path)
    args = parser.parse_args(argv)
    with args.state.open("rb") as handle:
        data = handle.read(1024 * 1024 + 1)
    if len(data) > 1024 * 1024:
        parser.error("State exceeds 1 MiB")
    try:
        result = assess(json.loads(data))
    except (ValueError, UnicodeError):
        parser.error("Invalid JSON state")
    print(json.dumps(result, indent=2))
    return 0 if not result["blockers"] else 1

if __name__ == "__main__":
    raise SystemExit(main())