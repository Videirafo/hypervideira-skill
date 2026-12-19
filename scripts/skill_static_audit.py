"""Run individual static evaluations; never infer runtime compatibility."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

def audit(root, output, executable="skillevaluator", timeout=180):
    root, output = Path(root).resolve(), Path(output).resolve()
    if output.is_relative_to(root):
        raise ValueError("Reports must remain outside the source workspace")
    output.mkdir(parents=True, exist_ok=True)
    paths = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z"], encoding="utf-8").split("\0")
    records = {}
    for path in sorted(set(paths)):
        source = root / path
        if source.name != "SKILL.md" or not source.is_file() or not source.resolve().is_relative_to(root):
            continue
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        log = output / (hashlib.sha256(path.encode()).hexdigest() + ".log")
        code = None
        with log.open("wb") as stream:
            try:
                run = subprocess.run([executable, "validate", str(source.parent), "--tiers", "1"],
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

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--output", required=True)
    parser.add_argument("--executable", default="skillevaluator")
    args = parser.parse_args()
    records = audit(args.root, args.output, args.executable)
    print(json.dumps({"total": len(records), "passed": sum(r["static_pass"] for r in records.values())}))
    return int(not records or not all(r["static_pass"] for r in records.values()))

if __name__ == "__main__":
    raise SystemExit(main())
