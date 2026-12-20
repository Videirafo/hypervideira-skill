"""Stage reviewed synthetic SkillEvaluator cases outside the live catalog."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from .skill_static_audit import _read, collect, inventory

ROOT = Path(__file__).resolve().parents[1]
SUITES = ("agent-evaluation", "hypervideira-games")


def validate_suite(name, suite):
    if name not in SUITES or not isinstance(suite, dict) or suite.get("skill_name") != name:
        raise ValueError("Unexpected suite")
    cases = suite["evals"]
    if not isinstance(cases, list) or len(cases) < 10:
        raise ValueError("Incomplete suite")
    prompts = set()
    labels = set()
    for index, case in enumerate(cases, 1):
        if not isinstance(case, dict) or case.get("id") != f"{name}-{index:03d}":
            raise ValueError("Unexpected case id")
        active = case["should_trigger"]
        if type(active) is not bool or case.get("expected_skill") != (name if active else None):
            raise ValueError("Inconsistent trigger")
        labels.add(active)
        checks = case["assertions"]
        if not isinstance(checks, list) or not checks:
            raise ValueError("Expected case assertions")
        fields = [case["prompt"], case["expected_output"], *checks]
        if not all(isinstance(s, str) and s.strip() for s in fields):
            raise ValueError("Empty case field")
        prompts.add(" ".join(fields[0].casefold().split()))
    if len(prompts) != len(cases) or labels != {True, False}:
        raise ValueError("Missing trigger coverage or repeated prompts")


def stage(name, audit, output):
    if name not in SUITES:
        raise ValueError("No reviewed suite")
    output = Path(output).resolve()
    audit = Path(audit).resolve()
    if output.is_relative_to(ROOT) or output.is_relative_to(audit):
        raise ValueError("Use a new external output directory")
    path, source_hash, package_hash = inventory(ROOT)[name]
    record = collect(ROOT, audit)[path]
    if (not record["static_pass"] or source_hash != record["sha256"]
            or package_hash != record["package_sha256"]):
        raise ValueError("Current package has no matching Tier 1 approval")
    # These suites apply only to instruction-only packages.
    data = (ROOT / path).read_bytes()
    manifest = json.dumps({"SKILL.md": source_hash}, sort_keys=True).encode()
    if (hashlib.sha256(data).hexdigest() != source_hash
            or hashlib.sha256(manifest).hexdigest() != package_hash):
        raise ValueError("Package contents changed")
    suite = _read(ROOT / "examples" / "skill-lift" / (name + ".json"))
    validate_suite(name, suite)
    encoded = (json.dumps(suite, ensure_ascii=False, indent=2) + "\n").encode()
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    folder = output / name
    (folder / "evals").mkdir(parents=True)
    (folder / "SKILL.md").write_bytes(data)
    (folder / "evals" / "evals.json").write_bytes(encoded)
    return {"name": name, "package_sha256": package_hash,
            "dataset_sha256": hashlib.sha256(encoded).hexdigest(),
            "cases": len(suite["evals"]), "status": "prepared", "runtime_pass": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=SUITES)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        report = stage(args.name, args.audit, args.output)
    except (ValueError, TypeError, OSError, KeyError, AttributeError, subprocess.SubprocessError):
        parser.exit(2, "Cannot prepare suite. Check Tier 1, dataset and new output path.\n")
    print(json.dumps(report))
    return 0
