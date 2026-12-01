"""Validate the structure of a QA report, not the truth of its evidence."""
import argparse
import json
from pathlib import Path

CORE = ("scope", "security", "privacy", "cost", "tests", "evidence")
CREATIVE = ("identity", "temporal_consistency", "material_motion", "lighting_texture", "mobile_performance", "static_fallback", "prompt_provenance", "audio_sync")
OPTIONAL = ("accessibility", "performance", "rollback", "rights") + CREATIVE

def evaluate(report):
    if not isinstance(report, dict) or type(report.get("schema")) is not int or report["schema"] != 1:
        return ["Invalid report schema"]
    profile = report.get("profile")
    if profile not in ("general", "creative-motion"):
        return ["Unknown profile"]
    if not isinstance(report.get("revision"), str) or not report["revision"].strip():
        return ["Missing revision"]
    gates = report.get("gates")
    if not isinstance(gates, dict):
        return ["Missing gates"]
    required = set(CORE) | (set(CREATIVE) if profile == "creative-motion" else set())
    errors = []
    for gate in sorted(set(CORE) | set(OPTIONAL)):
        entry = gates.get(gate)
        if not isinstance(entry, dict):
            errors.append(f"{gate}: missing or invalid")
            continue
        status = entry.get("status")
        proof = entry.get("evidence")
        if status not in ("pass", "fail", "not_verified", "not_applicable"):
            errors.append(f"{gate}: invalid status")
        elif status == "not_applicable" and gate in required:
            errors.append(f"{gate}: mandatory gate cannot be skipped")
        elif status in ("fail", "not_verified"):
            errors.append(f"{gate}: {status}")
        if not isinstance(proof, str) or not proof.strip():
            errors.append(f"{gate}: evidence or rationale required")
    if set(gates) - (set(CORE) | set(OPTIONAL)):
        errors.append("Unknown gate")
    return errors

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    args = parser.parse_args(argv)
    try:
        with args.report.open("rb") as handle:
            raw = handle.read(1024 * 1024 + 1)
        if len(raw) > 1024 * 1024:
            raise ValueError("Report too large")
        report = json.loads(raw)
        errors = evaluate(report)
    except (OSError, ValueError, RecursionError):
        errors = ["Report unreadable or invalid JSON"]
    print(json.dumps({"decision": "NO-GO" if errors else "GO (report structure only)", "errors": errors}, indent=2))
    return int(bool(errors))

if __name__ == "__main__":
    raise SystemExit(main())
