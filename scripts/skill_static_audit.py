"""Run individual static evaluations; never infer runtime compatibility."""
import argparse
import hashlib
import json
import re
import tempfile
from pathlib import Path
import subprocess

def audit(root, output, executable="skillevaluator", timeout=600):
    root, output = Path(root).resolve(), Path(output).resolve()
    if output.is_relative_to(root):
        raise ValueError("Reports must remain outside the source workspace")
    output.mkdir(parents=True, exist_ok=True)
    paths = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z"], encoding="utf-8").split("\0")
    records = {}
    for path in sorted(set(paths)):
        source = root / path
        if source.name != "SKILL.md":
            continue
        if not source.is_file() or source.resolve() != source:
            raise ValueError("Missing or linked skill")
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        log = output / (hashlib.sha256(path.encode()).hexdigest() + ".log")
        code = None
        with log.open("wb") as stream:
            try:
                run = subprocess.run([executable, "validate", str(source.parent), "--tiers", "1",
                                      "--output-dir", str(output / log.stem)],
                                     cwd=output, stdout=stream, stderr=subprocess.STDOUT, timeout=timeout)
                code = run.returncode
            except (OSError, subprocess.TimeoutExpired):
                pass
        records[path] = {"sha256": digest, "static_pass": code == 0 and digest == hashlib.sha256(source.read_bytes()).hexdigest(),
                         "exit_code": code, "log": log.name, "runtime_pass": False, "security_pass": False}
        temporary = output / "results.tmp"
        temporary.write_text(json.dumps(records, indent=2), encoding="utf-8")
        temporary.replace(output / "results.json")
    return records


# SkillEvaluator 1.5.0, Tier 1. Keep this list explicit for report format changes.
CHECKS = {
    "Schema & Repository Governance", "Semantic Version Validation", "Security Scan",
    "PII Scan", "License Compliance", "Code Risk Analysis", "Secrets Detection",
    "Code Integrity & Hygiene", "Unicode Smuggling Detection", "QUALITY",
    "SCRIPT_LINT", "Harness Compatibility",
}
HARNESSES = {"claude-code", "codex", "copilot-cli", "hermes", "openclaw", "opencode", "pi"}


PLUGIN = "plugins/hypervideiraskill/"
RESOURCE = re.compile(r"(?<![\w./-])(?:plugins/hypervideiraskill/)?(?:references|tools|scripts|docs|templates)/[a-zA-Z0-9_.-]+\.(?:md|py|json)\b")


def _source(root, path, tracked):
    source = root / path
    if path not in tracked or source.resolve() != source or not source.is_file():
        raise ValueError("Missing, untracked or linked resource: " + path)
    return source.read_bytes()


def _bundle(root, path, tracked):
    body = _source(root, path, tracked)
    if path != "SKILL.md" and any(f.name != "SKILL.md" for f in (root / path).parent.iterdir()):
        raise ValueError("Review additional resources: " + path)
    # The root design module is reference material here, never a nested skill.
    files = {}
    if path == "SKILL.md":
        if b"skills/ux-ui/SKILL.md" in body:
            files["references/design-engine.md"] = _source(root, "skills/ux-ui/SKILL.md", tracked)
            body = body.replace(b"skills/ux-ui/SKILL.md", b"references/design-engine.md")
        if b"REFERENCES.md" in body:
            files["REFERENCES.md"] = _source(root, "REFERENCES.md", tracked)
    files["SKILL.md"] = body
    prefix = PLUGIN if path.startswith(PLUGIN) else ""
    refs = set(RESOURCE.findall(body.decode("utf-8")))
    if "tools/team_workflow.py" in refs:
        refs.add("tools/skill_selector.py")
    if "scripts/orchestrate.py" in refs:
        refs.update(["scripts/quality_gate.py", "scripts/route.py"])
    if "references/design-engine.md" in files:
        refs.discard("references/design-engine.md")
        refs.update(RESOURCE.findall(files["references/design-engine.md"].decode("utf-8")))
    for ref in sorted(refs):
        files[ref] = _source(root, prefix + ref, tracked)
    return files


def inventory(root, destination=None):
    """Build only referenced package files. Bind every resource to the audit."""
    root = Path(root).resolve()
    if subprocess.check_output(["git", "-C", str(root), "rev-parse", "--show-prefix"]).strip():
        raise ValueError("Use the repository root")
    tracked = set(subprocess.check_output(
        ["git", "-C", str(root), "ls-files", "-z"], encoding="utf-8"
    ).split("\0"))
    items = {}
    for path in sorted(tracked):
        if Path(path).name != "SKILL.md":
            continue
        files = _bundle(root, path, tracked)
        match = re.match(rb"---\r?\nname: ([a-z0-9]+(?:-[a-z0-9]+)*)\r?\n", files["SKILL.md"])
        if not match:
            raise ValueError("Invalid package name: " + path)
        name = match[1].decode("ascii")
        if name in items:
            raise ValueError("Duplicate package name: " + name)
        hashes = {k: hashlib.sha256(data).hexdigest() for k, data in files.items()}
        digest = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()
        items[name] = [path, hashlib.sha256(_source(root, path, tracked)).hexdigest(), digest]
        if destination is not None:
            folder = Path(destination) / name
            folder.mkdir()
            for key, data in files.items():
                file = folder / key
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(data)
    if not items:
        raise ValueError("Empty inventory")
    return items


def _unique(pairs):
    values = dict(pairs)
    if len(values) != len(pairs):
        raise ValueError("Duplicate report key")
    return values


def _read(path):
    if path.resolve() != path or not path.is_file() or path.stat().st_size > 16_000_000:
        raise ValueError("Missing, linked or oversized report")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique)


def assess(name, report):
    """Keep loader predictions separate from the overall Tier 1 decision."""
    target = report["target_path"]
    if Path(target).name != name or set(report["harness_compatibility"]) != {target}:
        raise ValueError("Wrong audit target")
    loaders = {}
    for row in report["harness_compatibility"][target]:
        harness = row["harness"]
        if harness not in HARNESSES or harness in loaders:
            raise ValueError("Unexpected or duplicate harness")
        if Path(row["source_path"]) != Path(target) / "SKILL.md":
            raise ValueError("Mismatched harness source")
        loaders[harness] = row["status"] if row.get("coverage") == "assessed" else "unverified"
    checks = report["results"]
    passed = (
        report.get("overall_passed") is True and report.get("overall_status") == "passed"
        and report.get("total_errors") == 0 and report.get("total_skipped") == 0
        and report.get("incomplete_scans") == []
        and len(checks) == len(CHECKS) and {r["validator"] for r in checks} == CHECKS
        and all(r.get("passed") is True and r.get("status") == "passed"
                and r.get("skipped") is False for r in checks)
    )
    return passed, loaders


def collect(root, output):
    """Read a trusted local run, tied to the exact source inventory."""
    root, output = Path(root).resolve(), Path(output).resolve()
    if output.is_relative_to(root):
        raise ValueError("Reports must remain outside the source workspace")
    items = inventory(root)
    if _read(output / "inventory.json") != items:
        raise ValueError("Inventory changed since the audit")
    reports = output / "reports"
    summary = _read(reports / "catalog-summary.json")
    rows = summary["skills"]
    if (summary["total"] != len(items) or len(rows) != len(items)
            or {row["name"] for row in rows} != set(items)):
        raise ValueError("Incomplete or duplicate catalog entries")
    passed_count = sum(row.get("passed") is True for row in rows)
    if (any(type(row.get("passed")) is not bool for row in rows)
            or summary.get("passed") != passed_count
            or summary.get("failed") != len(rows) - passed_count
            or summary.get("overall_passed") is not (passed_count == len(rows))):
        raise ValueError("Inconsistent catalog verdict")
    records = {}
    for row in rows:
        name = row["name"]
        path, digest, package_digest = items[name]
        filename = row.get("json_report", "")
        passed, loaders = False, {}
        if (row.get("report_dir") == name and row.get("report_scope") == "single_skill"
                and re.fullmatch(r"skillevaluator-output-[a-zA-Z0-9-]+\.json", filename)):
            passed, loaders = assess(name, _read(reports / name / filename))
        records[path] = {
            "sha256": digest, "name": name, "package_sha256": package_digest,
            "static_pass": passed and row["passed"] is True,
            "harness": loaders, "runtime_pass": False, "security_pass": False,
        }
    return records


def packages(root, output, executable="skillevaluator", workers=1):
    """Run one catalog of independent, canonically named instruction packages."""
    root, output = Path(root).resolve(), Path(output).resolve()
    if output.is_relative_to(root):
        raise ValueError("Reports must remain outside the source workspace")
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        items = inventory(root, tmp)
        (output / "inventory.json").write_text(json.dumps(items), encoding="utf-8")
        with (output / "batch.log").open("xb") as log:
            run = subprocess.run(
                [executable, "validate", tmp, "--tiers", "1", "--workers", str(workers),
                 "--output-dir", str(output / "reports")],
                cwd=output, stdout=log, stderr=subprocess.STDOUT, timeout=7200,
            )
    records = collect(root, output)
    if run.returncode and all(r["static_pass"] for r in records.values()):
        raise ValueError("Evaluator failed despite positive individual results")
    return records


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--executable", default="skillevaluator")
    parser.add_argument("--workers", type=int, choices=(1, 2), default=1)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--packages", action="store_true")
    modes.add_argument("--collect", action="store_true")
    args = parser.parse_args(argv)
    if not args.packages and args.workers != 1:
        parser.error("--workers requires --packages")
    try:
        if args.collect or args.packages:
            records = (collect(args.root, args.output) if args.collect
                       else packages(args.root, args.output, args.executable, args.workers))
            with tempfile.NamedTemporaryFile(mode="w", dir=args.output, delete=False,
                                             encoding="utf-8") as tmp:
                json.dump(records, tmp, indent=2)
            Path(tmp.name).replace(args.output / "results.json")
        else:
            records = audit(args.root, args.output, args.executable)
    except (ValueError, OSError, subprocess.SubprocessError, KeyError, TypeError, AttributeError):
        parser.exit(2, "Audit failed. Check inventory, tool availability and report format.\n")
    passed = sum(r["static_pass"] for r in records.values())
    print(json.dumps({"total": len(records), "passed": passed}))
    return int(not records or passed != len(records))


if __name__ == "__main__":
    raise SystemExit(main())
