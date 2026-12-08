"""Offline advisory selection; no installation, network, render or provider invocation."""
import argparse
import json

PREFERENCES = {
    "historical-svg": ("svg",),
    "vector": ("svg",),
    "motion": ("svg", "remotion"),
    "3d": ("blender",),
    "generative": ("wan", "ltx"),
    "export": ("ffmpeg",),
}
GATES = ("available", "license_ok", "hardware_ok", "benchmark_ok")


def select(manifest):
    if not isinstance(manifest, dict):
        raise ValueError("Expected manifest object")
    task = manifest.get("task")
    if not isinstance(task, str) or task not in PREFERENCES:
        raise ValueError("Unknown task")
    budget = manifest.get("budget_cents", 0)
    remote = manifest.get("allow_remote", False)
    candidates = manifest.get("engines")
    if type(budget) is not int or budget < 0 or type(remote) is not bool:
        raise ValueError("Invalid policy")
    if not isinstance(candidates, list) or len(candidates) > 50:
        raise ValueError("Invalid candidate list")
    preferred = PREFERENCES[task]
    accepted, rejected, seen = [], [], set()
    for item in candidates:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            raise ValueError("Invalid candidate")
        name = item["id"]
        if not name or name in seen:
            raise ValueError("Empty or duplicate ID")
        seen.add(name)
        reasons = []
        if name not in preferred:
            reasons.append("unsupported_task")
        mode = item.get("mode")
        if mode not in ("local", "remote"):
            reasons.append("unknown_mode")
        elif mode == "remote" and not remote:
            reasons.append("remote_not_authorized")
        if task == "historical-svg" and mode != "local":
            reasons.append("historical_requires_local")
        cost = item.get("cost_cents")
        if type(cost) is not int or cost < 0:
            reasons.append("unknown_cost")
        elif cost > budget:
            reasons.append("budget_exceeded")
        version = item.get("version")
        if not isinstance(version, str) or not version.strip():
            reasons.append("unknown_version")
        reasons.extend(gate for gate in GATES if item.get(gate) is not True)
        if reasons:
            rejected.append({"id": name, "reasons": reasons})
        else:
            accepted.append((mode != "local", cost, preferred.index(name), name))
    accepted.sort()
    return {
        "decision": "REVIEW_REQUIRED" if accepted else "NO-GO",
        "selected": accepted[0][3] if accepted else None,
        "eligible": [row[3] for row in accepted],
        "rejected": rejected,
        "evidence_independently_verified": False,
        "automatic_execution": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest")
    args = parser.parse_args()
    try:
        with open(args.manifest, encoding="utf-8") as source:
            result = select(json.load(source))
    except (OSError, ValueError):
        parser.exit(2, "Invalid engine manifest\n")
    print(json.dumps(result, indent=2))
    return int(result["decision"] == "NO-GO")


if __name__ == "__main__":
    raise SystemExit(main())
