"""Evaluate prerequisites for a stable release without publishing anything."""
import argparse
import json
import re
from pathlib import Path

if __package__:
    from .validate import ROOT, MODULES, validate
    from .quality_gate import evaluate
    from .privacy import check as privacy_check
else:
    from validate import ROOT, MODULES, validate
    from quality_gate import evaluate
    from privacy import check as privacy_check

REQUIRED_MODULES = ("auditor", "orchestrator", "intelligence", "guardian")
PLATFORMS = ("linux", "windows")

def assess(root, modules, report=None, expected_revision=None):
    blockers = []
    if validate(root):
        blockers.append("repository_validation_failed")
    if privacy_check(root):
        blockers.append("public_privacy_signal")
    for name in REQUIRED_MODULES:
        if name not in modules or not (root / "skills" / name / "SKILL.md").is_file():
            blockers.append("missing_module:" + name)
    if not (root / "scripts" / "guardian.py").is_file():
        blockers.append("guardian_runtime_missing")
    if not isinstance(report, dict):
        blockers.append("release_evidence_missing")
    else:
        revision = report.get("revision")
        if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
            blockers.append("revision_invalid")
        if not isinstance(expected_revision, str) or not re.fullmatch(r"[0-9a-f]{40}", expected_revision):
            blockers.append("expected_revision_missing_or_invalid")
        elif revision != expected_revision:
            blockers.append("release_revision_mismatch")
        qa = report.get("quality_report")
        if not isinstance(qa, dict) or qa.get("revision") != revision or qa.get("profile") != "general" or evaluate(qa):
            blockers.append("quality_report_invalid")
        for platform in PLATFORMS:
            platforms = report.get("platforms")
            item = platforms.get(platform) if isinstance(platforms, dict) else None
            if not isinstance(item, dict) or item.get("status") != "pass" or item.get("revision") != revision or not isinstance(item.get("evidence"), str) or not item["evidence"].strip():
                blockers.append("platform_evidence_missing:" + platform)
    return {"decision": "NO-GO" if blockers else "READY_FOR_HUMAN_REVIEW",
            "blockers": blockers, "publication": "not_authorized",
            "evidence_authenticity": "not_verified_by_this_tool"}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--revision", help="Exact reviewed Git commit SHA")
    args = parser.parse_args(argv)
    report = None
    if args.report:
        try:
            with args.report.open("rb") as handle:
                raw = handle.read(1024 * 1024 + 1)
            if len(raw) > 1024 * 1024:
                raise ValueError("oversized")
            report = json.loads(raw)
        except (OSError, ValueError, RecursionError):
            print(json.dumps({"decision": "NO-GO", "blockers": ["invalid_report"], "publication": "not_authorized"}))
            return 1
    result = assess(ROOT, MODULES, report, args.revision)
    print(json.dumps(result, indent=2))
    return int(result["decision"] == "NO-GO")

if __name__ == "__main__":
    raise SystemExit(main())
