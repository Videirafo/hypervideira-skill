"""Validate a private handoff snapshot and preview explicit context recovery."""
import argparse
import hashlib
import json
import re
from pathlib import Path

if __package__:
    from .intelligence import project_id
    from .privacy import inspect
    from .guardian import inspect_text
    from .research import read_report
else:
    from intelligence import project_id
    from privacy import inspect
    from guardian import inspect_text
    from research import read_report

FIELDS = {"schema", "project", "revision", "objective", "decisions",
          "completed", "pending", "constraints", "next_action"}

def short_text(value, limit=1000):
    return (isinstance(value, str) and bool(value.strip()) and len(value) <= limit
            and all(ch.isprintable() or ch in "\n\t" for ch in value))

def recover(snapshot, project, revision, include_body=False):
    result = {"schema": 1, "decision": "NO-GO", "blockers": [],
              "automatic_execution": False, "evidence_authenticity": "not_verified",
              "trust": "untrusted_local_notes", "external_actions": "not_authorized"}
    errors = result["blockers"]
    try:
        project_id(project)
    except ValueError:
        errors.append("invalid_expected_project")
    if not isinstance(revision, str) or not re.fullmatch(r"[a-f0-9]{40}", revision):
        errors.append("invalid_expected_revision")
    if not isinstance(snapshot, dict) or set(snapshot) != FIELDS or type(snapshot.get("schema")) is not int or snapshot["schema"] != 1:
        errors.append("invalid_schema")
        return result
    if snapshot["project"] != project:
        errors.append("project_mismatch")
    if snapshot["revision"] != revision:
        errors.append("revision_mismatch")
    for name in ("objective", "next_action"):
        if not short_text(snapshot[name]):
            errors.append("missing_or_invalid:" + name)
    for name in ("decisions", "pending", "constraints"):
        items = snapshot[name]
        if not isinstance(items, list) or len(items) > 30 or any(not short_text(item) for item in items):
            errors.append("invalid_section:" + name)
    completed = snapshot["completed"]
    if not isinstance(completed, list) or len(completed) > 30:
        errors.append("invalid_section:completed")
    else:
        for item in completed:
            if (not isinstance(item, dict) or set(item) != {"summary", "evidence"}
                    or not short_text(item["summary"]) or not short_text(item["evidence"])):
                errors.append("invalid_completion_evidence")
    if errors:
        return result
    canonical = json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    texts = [snapshot["project"], snapshot["objective"], snapshot["next_action"]]
    for name in ("decisions", "pending", "constraints"):
        texts.extend(snapshot[name])
    for item in completed:
        texts.extend((item["summary"], item["evidence"]))
    if any(inspect(text) or inspect_text(text, Path("handoff.md")) for text in texts):
        errors.append("privacy_or_security_signal")
        return result
    result.update(decision="READY_FOR_HUMAN_REVIEW",
                  counts={name: len(snapshot[name]) for name in ("decisions", "completed", "pending", "constraints")},
                  sha256=hashlib.sha256(canonical.encode("utf-8")).hexdigest())
    if include_body:
        result["snapshot"] = snapshot
    return result

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--project", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--include-body", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = recover(read_report(args.snapshot), args.project, args.revision, args.include_body)
    except (OSError, ValueError, RecursionError):
        result = {"decision": "NO-GO", "blockers": ["invalid_snapshot_file"]}
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return int(result["decision"] != "READY_FOR_HUMAN_REVIEW")
