"""Filter tracked skills by agent. Loader checks alone never authorize execution."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

if __package__:
    from .skill_static_audit import collect, inventory, _read
else:
    from skill_static_audit import collect, inventory, _read

AGENTS = ("claude-code", "codex", "copilot", "hermes", "openclaw", "opencode",
          "pi", "cursor", "chatgpt", "gemini-cli")
MODES = ("native", "adapted", "mcp")
ALIASES = {"copilot-cli": "copilot", "claude": "claude-code", "gemini": "gemini-cli"}


def _approved(record, digest, package_digest, audited, loader):
    if not isinstance(record, dict) or record.get("mode") not in MODES:
        return False
    ref = record.get("evidence_ref")
    if not isinstance(ref, str) or not ref.strip():
        return False
    if record.get("sha256") != digest:
        return False
    if audited and (record.get("package_sha256") != package_digest
                    or (record["mode"] == "native" and loader != "loads")):
        return False
    return all(record.get(key) is True for key in ("static_pass", "runtime_pass", "security_pass"))


def catalog(root, evidence, audit_dir=None):
    """Reviewed evidence is a private trusted input, never read from a skill."""
    if not isinstance(evidence, dict):
        raise ValueError("Expected a mapping")
    root = Path(root).resolve()
    audited = audit_dir is not None
    reports = collect(root, audit_dir) if audited else {}
    result = {agent: {"available": [], "blocked": []} for agent in AGENTS}
    for name, (path, digest, package_digest) in inventory(root).items():
        by_agent = evidence.get(path, {})
        if not isinstance(by_agent, dict):
            raise ValueError("Invalid agent map")
        report = reports.get(path, {})
        current = (report.get("sha256") == digest and report.get("package_sha256") == package_digest)
        passed = current and report.get("static_pass") is True
        for agent in AGENTS:
            key = "copilot-cli" if agent == "copilot" else agent
            loader = report.get("harness", {}).get(key, "unverified") if current else "unverified"
            record = by_agent.get(agent)
            valid = (not audited or passed) and _approved(record, digest, package_digest, audited, loader)
            entry = {"path": path, "name": name, "sha256": digest, "package_sha256": package_digest,
                     "mode": record["mode"] if valid else "unverified",
                     "tier1": ("passed" if passed else "failed") if audited else "unverified",
                     "loader": loader, "review_candidate": passed and loader == "loads"}
            result[agent]["available" if valid else "blocked"].append(entry)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--audit", type=Path)
    parser.add_argument("--agent", choices=(*AGENTS, *ALIASES))
    view = parser.add_mutually_exclusive_group()
    view.add_argument("--summary", action="store_true")
    view.add_argument("--candidates", action="store_true", help="Static review only")
    view.add_argument("--select", metavar="NAME", help="Return only an approved route")
    args = parser.parse_args(argv)
    agent = ALIASES.get(args.agent, args.agent)
    if args.select and (not agent or not args.audit or not args.evidence):
        parser.error("--select requires --agent, --audit and --evidence")
    if args.candidates and not args.audit:
        parser.error("--candidates requires --audit")
    try:
        evidence = _read(args.evidence.resolve()) if args.evidence else {}
        result = catalog(args.root, evidence, args.audit)
    except (ValueError, OSError, subprocess.SubprocessError, KeyError, TypeError, AttributeError):
        parser.exit(2, "Invalid inventory, evidence or audit. Recheck the current revision.\n")
    if args.select:
        matches = [s for s in result[agent]["available"] if s["name"] == args.select]
        if len(matches) != 1:
            print("Route blocked", file=sys.stderr)
            return 1
        print(json.dumps({"agent": agent, **matches[0]}))
        return 0
    for key, groups in result.items():
        entries = groups["available"] + groups["blocked"]
        candidates = sorted(s["name"] for s in entries if s["review_candidate"])
        if args.summary:
            result[key] = {"total": len(entries), "review_candidates": len(candidates),
                           "available": len(groups["available"]), "blocked": len(groups["blocked"])}
        elif args.candidates:
            result[key] = {"review_only": candidates}
    print(json.dumps(result[agent] if agent else result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
