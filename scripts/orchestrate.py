"""Advisory workflow planner. No external execution, network or write operations."""
import argparse
import json
from pathlib import Path

if __package__:
    from .route import route
    from .quality_gate import evaluate
else:
    from route import route
    from quality_gate import evaluate

STAGES = (
    ("discovery", "product", "Record scope, constraints and acceptance criteria."),
    ("design", "engineering", "Choose the smallest reversible solution."),
    ("security", "security", "Review permissions and data boundaries."),
    ("implementation", "engineering", "Implement in an authorized isolated environment."),
    ("verification", "quality", "Run relevant tests and record actual evidence."),
    ("review", "quality", "Independently inspect results and unresolved risks."),
    ("release_review", "release", "Request explicit approval for external actions."),
)
BLOCKING = ("fail", "not_verified")

def plan(task):
    selected = set(route(task))
    selected.add("orchestrator")
    return {
        "schema": 1,
        "mode": "advisory_only",
        "modules": sorted(selected),
        "quality_profile": "creative-motion" if "creative-motion" in selected else "general",
        "stages": [{"id": name, "module": module, "objective": objective} for name, module, objective in STAGES],
        "external_actions": "not_authorized",
        "automatic_execution": False,
    }

def review_state(state):
    if not isinstance(state, dict) or type(state.get("schema")) is not int or state["schema"] != 1:
        return {"decision": "NO-GO", "reason": "invalid_state"}
    records = state.get("stages")
    if not isinstance(records, dict):
        return {"decision": "NO-GO", "reason": "missing_stages"}
    known = {item[0] for item in STAGES}
    if set(records) != known:
        return {"decision": "NO-GO", "reason": "stage_set_mismatch"}
    revision = state.get("revision")
    if not isinstance(revision, str) or not revision.strip():
        return {"decision": "NO-GO", "reason": "missing_revision"}
    for name, _, _ in STAGES:
        item = records[name]
        if not isinstance(item, dict):
            return {"decision": "NO-GO", "stage": name, "reason": "invalid_stage"}
        status = item.get("status")
        evidence = item.get("evidence")
        if status in BLOCKING:
            return {"decision": "NO-GO", "stage": name, "reason": status}
        if status != "pass" or not isinstance(evidence, str) or not evidence.strip():
            return {"decision": "NO-GO", "stage": name, "reason": "invalid_or_missing_evidence"}
    report = state.get("quality_report")
    profile = state.get("profile")
    if not isinstance(report, dict) or report.get("revision") != revision or report.get("profile") != profile:
        return {"decision": "NO-GO", "reason": "quality_report_scope_mismatch"}
    if evaluate(report):
        return {"decision": "NO-GO", "reason": "quality_report_failed"}
    return {"decision": "READY_FOR_HUMAN_REVIEW", "reason": "structure_valid", "external_actions": "not_authorized"}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--task")
    group.add_argument("--state", type=Path)
    args = parser.parse_args(argv)
    if args.task is not None:
        print(json.dumps(plan(args.task), indent=2))
        return 0
    try:
        with args.state.open("rb") as handle:
            raw = handle.read(1024 * 1024 + 1)
        if len(raw) > 1024 * 1024:
            raise ValueError("report too large")
        result = review_state(json.loads(raw))
    except (OSError, ValueError, RecursionError):
        result = {"decision": "NO-GO", "reason": "invalid_state_file"}
    print(json.dumps(result, indent=2))
    return int(result["decision"] == "NO-GO")

if __name__ == "__main__":
    raise SystemExit(main())
