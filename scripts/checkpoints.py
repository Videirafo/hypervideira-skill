"""Read-only workflow checkpoints; never run commands or grant permissions."""
import argparse
import json
from pathlib import Path
import re

if __package__:
    from .council import assess as assess_council
    from .research import assess as assess_research, read_report
    from .orchestrate import STAGES, review_state
    from .quality_gate import CORE, OPTIONAL, evaluate
else:
    from council import assess as assess_council
    from research import assess as assess_research, read_report
    from orchestrate import STAGES, review_state
    from quality_gate import CORE, OPTIONAL, evaluate

EVENTS = {
    "before-implementation": 3,
    "after-implementation": 4,
    "before-review": 5,
    "after-review": 6,
    "before-release": 7,
}
EARLY_GATES = ("scope", "security", "privacy", "cost")
STAGE_NAMES = tuple(name for name, _, _ in STAGES)
ALL_GATES = set(CORE) | set(OPTIONAL)
LIMIT = 1024 * 1024

def assess(event, state, revision):
    result = {"schema": 1, "event": event, "decision": "NO-GO",
              "blockers": [], "external_actions": "not_authorized",
              "evidence_authenticity": "not_verified", "automatic_execution": False}
    blockers = result["blockers"]
    if event not in EVENTS:
        raise ValueError("Unknown checkpoint")
    if not isinstance(revision, str) or not re.fullmatch(r"[a-f0-9]{40}", revision):
        blockers.append("invalid_expected_revision")
        return result
    if not isinstance(state, dict) or type(state.get("schema")) is not int or state["schema"] != 1:
        blockers.append("invalid_state")
        return result
    if state.get("revision") != revision:
        blockers.append("revision_mismatch")
    profile = state.get("profile")
    if profile not in ("general", "creative-motion"):
        blockers.append("invalid_profile")
    records = state.get("stages")
    if not isinstance(records, dict) or set(records) != set(STAGE_NAMES):
        blockers.append("stage_set_mismatch")
        return result
    required = STAGE_NAMES[:EVENTS[event]]
    result["required_stages"] = list(required)
    for name in STAGE_NAMES:
        record = records[name]
        if not isinstance(record, dict) or record.get("status") not in ("pass", "fail", "not_verified"):
            blockers.append("invalid_stage:" + name)
            continue
        status = record["status"]
        evidence = record.get("evidence")
        if status == "fail":
            blockers.append("failed_stage:" + name)
        elif name in required and status != "pass":
            blockers.append("pending_stage:" + name)
        if status == "pass" and (not isinstance(evidence, str) or not evidence.strip()):
            blockers.append("missing_stage_evidence:" + name)
    report = state.get("quality_report")
    if not isinstance(report, dict) or type(report.get("schema")) is not int or report["schema"] != 1:
        blockers.append("invalid_quality_report")
        return result
    if report.get("revision") != revision or report.get("profile") != profile:
        blockers.append("quality_scope_mismatch")
    gates = report.get("gates")
    if not isinstance(gates, dict) or set(gates) != ALL_GATES:
        blockers.append("gate_set_mismatch")
        return result
    for name in sorted(ALL_GATES):
        record = gates[name]
        if not isinstance(record, dict) or record.get("status") not in ("pass", "fail", "not_verified", "not_applicable"):
            blockers.append("invalid_gate:" + name)
            continue
        status = record["status"]
        if status == "fail":
            blockers.append("failed_gate:" + name)
        if name in EARLY_GATES and status != "pass":
            blockers.append("pending_early_gate:" + name)
        if status in ("pass", "not_applicable") and (not isinstance(record.get("evidence"), str) or not record["evidence"].strip()):
            blockers.append("missing_gate_evidence:" + name)
        if name in CORE and status == "not_applicable":
            blockers.append("mandatory_gate_skipped:" + name)
    if EVENTS[event] >= 5:
        result["required_quality_review"] = True
        if evaluate(report):
            blockers.append("quality_report_failed")
    if event == "before-release" and review_state(state)["decision"] != "READY_FOR_HUMAN_REVIEW":
        blockers.append("release_review_incomplete")
    if not blockers:
        result["decision"] = "READY_FOR_HUMAN_REVIEW"
    return result

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--event", choices=EVENTS, required=True)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--research", type=Path, help="Require a revision-matched research report")
    parser.add_argument("--council", type=Path, help="Require a revision-matched council report")
    args = parser.parse_args(argv)
    try:
        if args.state.is_symlink() or not args.state.is_file():
            raise ValueError("Unsafe state")
        with args.state.open("rb") as handle:
            raw = handle.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError("Oversized state")
        result = assess(args.event, json.loads(raw), args.revision)
        if args.research is not None:
            research = assess_research(read_report(args.research), args.revision)
            result["research"] = research
            if research["decision"] != "READY_FOR_HUMAN_REVIEW":
                result["decision"] = "NO-GO"
                result["blockers"].append("research_review_incomplete")
        if args.council is not None:
            council = assess_council(read_report(args.council), args.revision)
            result["council"] = council
            if council["decision"] != "READY_FOR_HUMAN_REVIEW":
                result["decision"] = "NO-GO"
                result["blockers"].append("council_review_incomplete")
    except (OSError, ValueError, RecursionError):
        result = {"decision": "NO-GO", "blockers": ["invalid_state_file"],
                  "external_actions": "not_authorized"}
    print(json.dumps(result, indent=2))
    return int(result["decision"] != "READY_FOR_HUMAN_REVIEW")
