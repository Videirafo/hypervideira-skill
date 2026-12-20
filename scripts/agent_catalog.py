"""Filter tracked skills by agent. Loader checks alone never authorize execution."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

if __package__:
    from .adapters import HEADER, CURSOR_HEADER, TARGETS
    from .privacy import inspect
    from .proposals import matches as matches_scope, MAX_PROPOSAL
    from .skill_static_audit import collect, inventory, _read
else:
    from adapters import HEADER, CURSOR_HEADER, TARGETS
    from privacy import inspect
    from proposals import matches as matches_scope, MAX_PROPOSAL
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


def _preview(root, agent, entry, scope, proposal):
    """Private helper for entries taken directly from the audited catalog."""
    if (scope not in ("simulate", "draft") or not matches_scope(scope, proposal)
            or not entry["review_candidate"]):
        return None
    result = {"agent": agent, "name": entry["name"], "scope": scope,
              "source": entry["path"], "sha256": entry["sha256"],
              "package_sha256": entry["package_sha256"], "suggested_path": TARGETS[agent],
              "decision": "REVIEW_ONLY", "external_actions": False, "installed": False,
              "runtime_verified": False}
    if scope == "simulate":
        return result
    path = Path(root).resolve() / entry["path"]
    if path.resolve() != path or not path.is_file():
        raise ValueError("Invalid source")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != entry["sha256"]:
        raise ValueError("Source changed after review")
    prefix = CURSOR_HEADER if agent == "cursor" else ""
    content = prefix + HEADER + "Source: " + entry["path"] + "\n\n" + data.decode("utf-8")
    if inspect(content, plugin_source=entry["path"].startswith("plugins/hypervideiraskill/")):
        raise ValueError("Preview failed privacy check")
    result["content"] = content
    result["content_sha256"] = hashlib.sha256(content.encode("utf-8")).hexdigest()
    return result


def preview(root, audit, agent, name, scope, proposal):
    groups = catalog(root, {}, audit)[agent]
    for entry in groups["blocked"]:
        if entry["name"] == name:
            return _preview(root, agent, entry, scope, proposal)
    return None


def check_previews(root, audit):
    """Render every predicted loader pair locally. Never install or approve."""
    summary = {}
    for agent, groups in catalog(root, {}, audit).items():
        entries = groups["blocked"]
        count = 0
        for entry in entries:
            if not entry["review_candidate"]:
                continue
            draft = _preview(root, agent, entry, "draft", '{"action":"draft"}')
            if not draft or not draft["content"]:
                raise ValueError("Missing draft")
            count += 1
        summary[agent] = {"total": len(entries), "rendered": count,
                          "withheld": len(entries) - count, "runtime_verified": False}
    return summary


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
    view.add_argument("--preview", metavar="NAME", help="Read a proposed action from stdin")
    view.add_argument("--check-previews", action="store_true", help="Check all local renderers")
    parser.add_argument("--scope", choices=("simulate", "draft"))
    args = parser.parse_args(argv)
    agent = ALIASES.get(args.agent, args.agent)
    if args.preview is not None:
        if not (args.preview and agent and args.audit and args.scope) or args.evidence:
            parser.error("--preview requires a name, --agent, --audit and --scope without --evidence")
    elif args.scope:
        parser.error("--scope requires --preview")
    if args.check_previews and (not args.audit or agent or args.evidence):
        parser.error("--check-previews requires only --audit and optionally --root")
    if args.select is not None and (not args.select or not agent or not args.audit or not args.evidence):
        parser.error("--select requires --agent, --audit and --evidence")
    if args.candidates and not args.audit:
        parser.error("--candidates requires --audit")
    try:
        if args.check_previews:
            print(json.dumps(check_previews(args.root, args.audit), indent=2))
            return 0
        if args.preview is not None:
            result = preview(args.root, args.audit, agent, args.preview, args.scope,
                             sys.stdin.read(MAX_PROPOSAL + 1))
            if result is None:
                print("Preview blocked", file=sys.stderr)
                return 1
            print(json.dumps(result))
            return 0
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
