"""Combine explicitly supplied specialist reviews; never simulate independent agents."""
import argparse
import hashlib
import json
from pathlib import Path
import re

if __package__:
    from .research import read_report, nonempty
    from .privacy import inspect
    from .guardian import inspect_text
else:
    from research import read_report, nonempty
    from privacy import inspect
    from guardian import inspect_text

ROLES = {
    "product": "Verify requirements, scope and user outcomes.",
    "architecture": "Verify boundaries, dependencies and reversibility.",
    "engineering": "Inspect changes, contracts and failure paths.",
    "security": "Review access, privacy and trust boundaries.",
    "quality": "Review actual tests, regressions and acceptance evidence.",
}
FIELDS = {"schema", "revision", "reviews", "findings"}
REVIEW_FIELDS = {"status", "reviewer", "evidence"}
FINDING_FIELDS = {"role", "severity", "status", "description", "evidence"}

def assess(report, revision):
    result = {"schema": 1, "decision": "NO-GO", "blockers": [],
              "reviewer_identity_verified": False, "independence_verified": False,
              "evidence_authenticity": "not_verified", "agents_launched": False,
              "external_actions": "not_authorized"}
    errors = result["blockers"]
    if not isinstance(revision, str) or not re.fullmatch(r"[a-f0-9]{40}", revision):
        errors.append("invalid_expected_revision")
        return result
    if (not isinstance(report, dict) or set(report) != FIELDS
            or type(report.get("schema")) is not int or report["schema"] != 1):
        errors.append("invalid_schema")
        return result
    if report["revision"] != revision:
        errors.append("revision_mismatch")
    reviews = report["reviews"]
    if not isinstance(reviews, dict) or set(reviews) != set(ROLES):
        errors.append("review_set_mismatch")
        return result
    texts = []
    reviewers = set()
    passed = 0
    for role in ROLES:
        item = reviews[role]
        if not isinstance(item, dict) or set(item) != REVIEW_FIELDS:
            errors.append("invalid_review:" + role)
            continue
        if item["status"] not in ("pass", "fail", "not_verified"):
            errors.append("invalid_status:" + role)
        elif item["status"] != "pass":
            errors.append("review_not_passed:" + role)
        else:
            passed += 1
        if not nonempty(item["reviewer"], 120) or not nonempty(item["evidence"]):
            errors.append("missing_review_evidence:" + role)
        else:
            reviewers.add(item["reviewer"].strip().casefold())
            texts.extend((item["reviewer"], item["evidence"]))
    findings = report["findings"]
    if not isinstance(findings, list) or len(findings) > 100:
        errors.append("invalid_findings")
        return result
    opened = 0
    for item in findings:
        if (not isinstance(item, dict) or set(item) != FINDING_FIELDS
                or not isinstance(item["role"], str) or item["role"] not in ROLES
                or item["severity"] not in ("critical", "high", "medium", "low")
                or item["status"] not in ("open", "resolved")
                or not nonempty(item["description"]) or not nonempty(item["evidence"])):
            errors.append("invalid_finding")
            continue
        texts.extend((item["description"], item["evidence"]))
        if item["status"] == "open":
            opened += 1
    if opened:
        errors.append("unresolved_findings")
    if any(inspect(value) or inspect_text(value, Path("review.md")) for value in texts):
        errors.append("privacy_or_security_signal")
    result.update(roles_required=len(ROLES), roles_passed=passed,
                  distinct_declared_reviewers=len(reviewers), open_findings=opened)
    if not errors:
        result["decision"] = "READY_FOR_HUMAN_REVIEW"
        canonical = json.dumps(report, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
        result["sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return result

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    args = parser.parse_args(argv)
    try:
        result = assess(read_report(args.report), args.revision)
    except (OSError, ValueError, RecursionError):
        result = {"decision": "NO-GO", "blockers": ["invalid_report_file"],
                  "external_actions": "not_authorized"}
    print(json.dumps(result, indent=2))
    return int(result["decision"] != "READY_FOR_HUMAN_REVIEW")
