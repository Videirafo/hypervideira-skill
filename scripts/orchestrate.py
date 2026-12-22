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

# Explicit functional routing reuses existing specialist instructions.
# These are review candidates, not runtime compatibility or permission grants.
BUSINESS_FUNCTIONS = {
    "strategy": [
        [
            "product-strategy",
            "research",
            "offer-economics"
        ],
        "candidate",
        "Confirm business goals and success criteria."
    ],
    "technology": [
        [
            "architecture",
            "lean-engineering",
            "security-privacy"
        ],
        "candidate",
        "Confirm system boundaries and authorized changes."
    ],
    "customer-support": [
        [
            "customer-agent",
            "knowledge-curation",
            "lifecycle-messaging"
        ],
        "candidate",
        "Confirm service policies and escalation rules."
    ],
    "sales": [
        [
            "sales-crm",
            "conversion-copy",
            "lifecycle-messaging"
        ],
        "candidate",
        "Verify claims, customer consent and commercial constraints."
    ],
    "marketing": [
        [
            "paid-media-audit",
            "seo-geo",
            "competitive-funnel",
            "creative-testing"
        ],
        "candidate",
        "Verify public sources, claims, budget limits and measurement."
    ],
    "creative": [
        [
            "brand-content",
            "multichannel-content",
            "video-postproduction",
            "asset-rights-ledger"
        ],
        "candidate",
        "Confirm identity, rights, channel and delivery criteria."
    ],
    "analytics": [
        [
            "data-analytics",
            "evidence-provenance"
        ],
        "candidate",
        "Confirm metric definitions, source quality and missing data."
    ],
    "operations": [
        [
            "documentation-handoff",
            "workflow-reliability",
            "calendar-scheduling"
        ],
        "candidate",
        "Confirm process owner, dependencies and recovery."
    ],
    "finance": [
        [
            "offer-economics",
            "data-analytics",
            "event-reconciliation"
        ],
        "partial",
        "Accounting, forecasts and financial decisions require domain review; no inferred approval."
    ],
    "people": [
        [
            "documentation-handoff",
            "governance"
        ],
        "partial",
        "Human resources and employment decisions require qualified human review; no automated ranking."
    ],
    "procurement": [
        [
            "research",
            "offer-economics",
            "governance"
        ],
        "partial",
        "Supplier diligence, inventory forecasting and purchasing require separate verification."
    ]
}

CONTEXT_CHECKS = (
    "Use only the authorized project scope and current revision.",
    "Check goals, constraints, approved materials and relevant decisions.",
    "Minimize sensitive information; keep project memory and evidence private.",
    "Record unknowns and ask for missing facts before making claims.",
    "Require independent evidence review before delivery or external action.",
)

def business_route(function):
    if function not in BUSINESS_FUNCTIONS:
        raise ValueError("Unknown business function")
    names, coverage, boundary = BUSINESS_FUNCTIONS[function]
    return {
        "function": function,
        "specialist_candidates": list(names),
        "coverage": coverage,
        "boundary": boundary,
        "context_checks": list(CONTEXT_CHECKS),
        "runtime_verified": False,
        "review_required": True,
    }

def plan(task, business_function=None):
    selected = set(route(task))
    selected.add("orchestrator")
    result = {
        "schema": 1,
        "mode": "advisory_only",
        "modules": sorted(selected),
        "quality_profile": "creative-motion" if "creative-motion" in selected else "general",
        "stages": [{"id": name, "module": module, "objective": objective} for name, module, objective in STAGES],
        "external_actions": "not_authorized",
        "automatic_execution": False,
    }
    if business_function is not None:
        result["business_route"] = business_route(business_function)
    return result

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
    parser.add_argument("--business-function", choices=tuple(BUSINESS_FUNCTIONS))
    args = parser.parse_args(argv)
    if args.business_function is not None and args.task is None:
        parser.error("--business-function requires --task")
    if args.task is not None:
        print(json.dumps(plan(args.task, args.business_function), indent=2))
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
