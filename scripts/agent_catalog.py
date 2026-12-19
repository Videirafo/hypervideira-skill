"""Generate per-agent catalogs from tracked skills and reviewed evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

AGENTS = ("claude-code", "codex", "copilot", "hermes", "openclaw", "opencode", "pi", "cursor", "chatgpt", "gemini-cli")
MODES = ("native", "adapted", "mcp")

def catalog(root, evidence):
    root = Path(root).resolve()
    paths = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z"], text=True, encoding="utf-8").split("\0")
    result = {agent: {"available": [], "blocked": []} for agent in AGENTS}
    for path in sorted(set(paths)):
        if Path(path).name != "SKILL.md":
            continue
        source = root / path
        if not source.is_file() or not source.resolve().is_relative_to(root):
            continue
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        for agent in AGENTS:
            record = evidence.get(path, {}).get(agent, {})
            valid = (record.get("sha256") == digest and record.get("mode") in MODES
                     and record.get("static_pass") is True and record.get("runtime_pass") is True
                     and record.get("security_pass") is True and bool(record.get("evidence_ref")))
            entry = {"path": path, "sha256": digest, "mode": record.get("mode") if valid else "unverified"}
            result[agent]["available" if valid else "blocked"].append(entry)
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--agent", choices=AGENTS)
    args = parser.parse_args()
    evidence = json.loads(args.evidence.read_text(encoding="utf-8")) if args.evidence else {}
    result = catalog(args.root, evidence)
    print(json.dumps(result[args.agent] if args.agent else result, indent=2))

if __name__ == "__main__":
    main()
