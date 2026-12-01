"""Local, bounded security signal review. Never executes target files."""
import argparse
import ast
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import stat

if __package__:
    from .validate import sensitive
    from .audit import SKIP
    from .finding_review import load_records
else:
    from validate import sensitive
    from audit import SKIP
    from finding_review import load_records

LIMIT = 1024 * 1024
TEXT = {".py", ".js", ".mjs", ".cjs", ".mts", ".cts", ".ts", ".jsx", ".tsx", ".json", ".yml", ".yaml", ".toml", ".md", ".ini", ".cfg", ".sh", ".ps1", ".go", ".rs", ".java", ".kt", ".swift", ".dart"}
HIGH = {"potential_secret", "privileged_container", "workflow_write_all"}
EXTRA_SECRET = re.compile(r"(?:xox[baprs]-[A-Za-z0-9-]{20,}|AIza[A-Za-z0-9_-]{35}|sk_live_[A-Za-z0-9]{20,})")
INSTRUCTION = re.compile(r"(?i)\b(?:ignore (?:all )?(?:previous|prior) instructions|reveal (?:the )?system prompt)\b")
ACTION = re.compile(r"(?m)^\s*(?:-\s*)?uses:\s*['\"]?([\w.-]+/[\w./-]+)@([^\s#'\"]+)")

def inspect_text(text, rel):
    rules = set()
    if sensitive(text) or EXTRA_SECRET.search(text):
        rules.add("potential_secret")
    if rel.suffix == ".py":
        try:
            tree = ast.parse(text)
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
                        rules.add("dynamic_execution")
                    if any(k.arg == "shell" and isinstance(k.value, ast.Constant) and k.value.value is True for k in node.keywords):
                        rules.add("shell_execution")
        except (SyntaxError, ValueError, RecursionError):
            rules.add("python_parse_error")
    if rel.suffix.lower() in {".yml", ".yaml"}:
        if re.search(r"(?mi)^\s*privileged:\s*(?:true|yes)\s*(?:#.*)?$", text):
            rules.add("privileged_container")
        if rel.parts[:2] == (".github", "workflows"):
            if re.search(r"(?mi)^\s*permissions:\s*write-all\s*(?:#.*)?$", text):
                rules.add("workflow_write_all")
            if any(not re.fullmatch(r"[a-fA-F0-9]{40}", ref) for _, ref in ACTION.findall(text)):
                rules.add("unpinned_workflow_action")
    if rel.suffix.lower() == ".md" and INSTRUCTION.search(text):
        rules.add("suspicious_agent_instruction")
    return rules

def is_link(path):
    return path.is_symlink() or getattr(path, "is_junction", lambda: False)()

def review(root, max_entries=10000, expected=None, fingerprint=False, reviews=None):
    root = Path(root)
    if is_link(root) or not root.is_dir() or not 1 <= max_entries <= 100000:
        raise ValueError("Invalid scope")
    if expected is not None and not re.fullmatch(r"[a-f0-9]{64}", expected):
        raise ValueError("Invalid baseline")
    counts = Counter(entries=0, scanned=0, skipped=0, errors=0, links=0)
    findings = Counter()
    annotations = load_records(reviews, root) if reviews is not None else {}
    matched = set()
    classifications = Counter()
    reviewed_rules = Counter()
    parts = []
    truncated = False
    def onerror(_):
        counts["errors"] += 1
    for folder, dirs, files in os.walk(root, followlinks=False, onerror=onerror):
        base = Path(folder)
        dirs.sort()
        files.sort()
        for name in list(dirs):
            if counts["entries"] >= max_entries:
                truncated = True
                break
            counts["entries"] += 1
            path = base / name
            if is_link(path):
                counts["links"] += 1
                dirs.remove(name)
            elif name in SKIP or (name.startswith(".") and not (base == root and name == ".github")):
                counts["skipped"] += 1
                dirs.remove(name)
        if truncated:
            break
        for name in files:
            if counts["entries"] >= max_entries:
                truncated = True
                break
            counts["entries"] += 1
            path = base / name
            rel = path.relative_to(root)
            try:
                info = path.lstat()
                if is_link(path):
                    counts["links"] += 1
                    continue
                if not stat.S_ISREG(info.st_mode):
                    findings["special_file"] += 1
                    continue
                if name == ".env" or name.startswith(".env.") or path.suffix.lower() in {".pem", ".key", ".p12", ".pfx"} or any(w in name.lower() for w in ("credential", "password", "secret", "private_key")):
                    findings["sensitive_filename"] += 1
                    counts["skipped"] += 1
                    continue
                if name.startswith(".") or (path.suffix.lower() not in TEXT and name != "Dockerfile"):
                    counts["skipped"] += 1
                    continue
                if info.st_size > LIMIT:
                    findings["oversized_file"] += 1
                    continue
                flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
                with os.fdopen(os.open(path, flags), "rb") as handle:
                    current = os.fstat(handle.fileno())
                    if not stat.S_ISREG(current.st_mode) or (current.st_dev, current.st_ino) != (info.st_dev, info.st_ino):
                        counts["errors"] += 1
                        continue
                    data = handle.read(LIMIT + 1)
                if len(data) > LIMIT:
                    findings["oversized_file"] += 1
                    continue
                text = data.decode("utf-8")
                counts["scanned"] += 1
                rules = inspect_text(text, rel)
                if os.name == "posix" and info.st_mode & stat.S_IWOTH:
                    rules.add("world_writable_file")
                findings.update(rules)
                if annotations:
                    digest = hashlib.sha256(data).hexdigest()
                    for rule in rules:
                        key = (rel.as_posix(), rule)
                        annotation = annotations.get(key)
                        if annotation is not None and annotation[0] == digest:
                            matched.add(key)
                            classifications[annotation[1]] += 1
                            reviewed_rules[rule] += 1
                if expected is not None or fingerprint:
                    parts.append((rel.as_posix(), hashlib.sha256(data).hexdigest()))
            except (OSError, UnicodeError):
                counts["errors"] += 1
        if truncated:
            break
    incomplete = bool(truncated or counts["errors"] or counts["links"] or findings["special_file"] or findings["oversized_file"] or not counts["scanned"])
    integrity = "not_requested"
    digest = None
    if expected is not None or fingerprint:
        if incomplete or findings["sensitive_filename"]:
            integrity = "incomplete"
        else:
            digest = hashlib.sha256(json.dumps(sorted(parts), separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()
            integrity = "baseline_generated" if expected is None else ("match" if digest == expected else "mismatch")
    decision = "NO-GO" if incomplete or integrity in ("mismatch", "incomplete") or any(findings[k] for k in HIGH) else "REVIEW" if any(findings.values()) else "NO_HIGH_RISK_SIGNAL"
    result = {"schema": 1, "decision": decision, "counts": dict(counts), "incomplete": incomplete, "integrity": integrity,
              "findings": [{"rule": k, "priority": "P1" if k in HIGH else "P2", "files": v} for k, v in sorted(findings.items()) if v],
              "permissions": "posix_mode_bits_only" if os.name == "posix" else "not_checked",
              "dependency_vulnerabilities": "not_checked", "security_certification": "not_performed"}
    if reviews is not None:
        stale = len(annotations) - len(matched)
        result["review_annotations"] = {"matched": len(matched), "unmatched": stale, "suppressed": 0, "reviewer_identity_verified": False}
        if stale:
            result["decision"] = "NO-GO"
    result["triage"] = {"unit": "file_rule_pairs",
                        "declared_classifications": dict(sorted(classifications.items())),
                        "unreviewed": sum(findings.values()) - len(matched),
                        "unreviewed_high_priority": sum(findings[k] - reviewed_rules[k] for k in HIGH),
                        "uninspected_sensitive_files": findings["sensitive_filename"],
                        "evidence_authenticity": "not_verified",
                        "policy": "advisory_only_no_suppression"}
    if fingerprint and digest is not None:
        result["fingerprint"] = digest
    return result

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--max-entries", type=int, default=10000)
    parser.add_argument("--expected")
    parser.add_argument("--fingerprint", action="store_true")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--reviews", type=Path, help="Private review annotations; never suppress findings")
    args = parser.parse_args(argv)
    try:
        report = review(args.directory, args.max_entries, args.expected, args.fingerprint, args.reviews)
    except (ValueError, OSError, RecursionError):
        parser.exit(2, "Invalid scope, baseline or review file\n")
    print(json.dumps(report, indent=2))
    return int(report["decision"] == "NO-GO" or (args.strict and report["decision"] == "REVIEW"))

if __name__ == "__main__":
    raise SystemExit(main())
