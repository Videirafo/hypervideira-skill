"""Bounded offline project inventory. No source text, filenames or secrets in output."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat

SKIP = {".git", "node_modules", ".venv", "venv", "__pycache__", ".next", "dist", "build", "vendor", "coverage", ".cache"}
SOURCE = {".py", ".js", ".jsx", ".ts", ".tsx", ".css", ".html", ".java", ".kt", ".swift", ".rs", ".go", ".cs", ".dart", ".gd"}
MANIFESTS = {"package.json", "pyproject.toml", "requirements.txt", "Cargo.toml", "go.mod", "pubspec.yaml", "Gemfile"}
LOCKS = {"package-lock.json", "pnpm-lock.yaml", "yarn.lock", "uv.lock", "poetry.lock", "Cargo.lock", "go.sum", "pubspec.lock", "Gemfile.lock"}
MARKERS = {"README.md", "LICENSE", "SECURITY.md", "AGENTS.md"}
SENSITIVE_SUFFIX = {".pem", ".key", ".pfx", ".p12", ".sqlite", ".db"}
MAX_BYTES = 1024 * 1024

def audit(root, limit=10000):
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Select an existing non-symlink directory")
    if not 1 <= limit <= 100000:
        raise ValueError("Invalid entry limit")
    counts = dict(entries=0, source_files=0, hashed_files=0, skipped_large=0,
                  skipped_sensitive=0, skipped_links=0, skipped_generated=0,
                  skipped_hidden=0, read_errors=0, manifests=0, lockfiles=0)
    hashes = {}
    markers = set()
    tests = ci = False
    truncated = False
    def walk_error(_):
        counts["read_errors"] += 1
    for folder, dirs, files in os.walk(root, followlinks=False, onerror=walk_error):
        base = Path(folder)
        dirs.sort()
        files.sort()
        for name in list(dirs):
            if counts["entries"] >= limit:
                truncated = True
                break
            counts["entries"] += 1
            path = base / name
            if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
                counts["skipped_links"] += 1
                dirs.remove(name)
            elif name in SKIP:
                counts["skipped_generated"] += 1
                dirs.remove(name)
            elif name.startswith(".") and not (base == root and name == ".github"):
                counts["skipped_hidden"] += 1
                dirs.remove(name)
            elif name in ("tests", "test", "__tests__"):
                tests = True
            elif base == root / ".github" and name == "workflows":
                ci = True
        if truncated:
            break
        for name in files:
            if counts["entries"] >= limit:
                truncated = True
                break
            counts["entries"] += 1
            path = base / name
            suffix = path.suffix.lower()
            try:
                info = path.lstat()
                if stat.S_ISLNK(info.st_mode):
                    counts["skipped_links"] += 1
                    continue
                if not stat.S_ISREG(info.st_mode):
                    continue
                if name.startswith(".") or suffix in SENSITIVE_SUFFIX or any(w in name.lower() for w in ("secret", "credential", "password", "token", "private")):
                    counts["skipped_sensitive"] += 1
                    continue
                if base == root and name in MARKERS:
                    markers.add(name)
                if name in MANIFESTS:
                    counts["manifests"] += 1
                if name in LOCKS:
                    counts["lockfiles"] += 1
                if suffix not in SOURCE:
                    continue
                counts["source_files"] += 1
                if info.st_size > MAX_BYTES:
                    counts["skipped_large"] += 1
                    continue
                flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
                fd = os.open(path, flags)
                with os.fdopen(fd, "rb") as handle:
                    current = os.fstat(handle.fileno())
                    if not stat.S_ISREG(current.st_mode) or (current.st_dev, current.st_ino) != (info.st_dev, info.st_ino):
                        counts["read_errors"] += 1
                        continue
                    data = handle.read(MAX_BYTES + 1)
                if len(data) > MAX_BYTES:
                    counts["skipped_large"] += 1
                    continue
                if not data.strip():
                    continue
                digest = hashlib.sha256(data).digest()
                hashes[digest] = hashes.get(digest, 0) + 1
                counts["hashed_files"] += 1
            except OSError:
                counts["read_errors"] += 1
        if truncated:
            break
    groups = [n for n in hashes.values() if n > 1]
    signals = {"readme": "README.md" in markers, "license": "LICENSE" in markers,
               "security_policy": "SECURITY.md" in markers, "agent_guidance": "AGENTS.md" in markers,
               "test_directory": tests, "ci_directory": ci}
    risks = []
    if groups:
        risks.append("exact_duplicate_candidates")
    if counts["manifests"] and not counts["lockfiles"]:
        risks.append("manifest_without_detected_lockfile")
    if not tests:
        risks.append("test_directory_not_detected")
    if not ci:
        risks.append("ci_directory_not_detected")
    if truncated or counts["read_errors"]:
        risks.append("incomplete_inventory")
    return {"schema": 1, "mode": "read_only", "counts": counts,
            "exact_duplicates": {"groups": len(groups), "extra_copies": sum(n-1 for n in groups)},
            "signals": signals, "documentation_and_structure_score": sum(signals.values()),
            "score_max": len(signals), "truncated": truncated, "risk_signals": risks,
            "dependency_vulnerabilities": "not_checked", "test_execution": "not_performed",
            "security_certification": "not_performed"}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--max-entries", type=int, default=10000)
    args = parser.parse_args(argv)
    try:
        print(json.dumps(audit(args.directory, args.max_entries), indent=2))
    except (ValueError, OSError):
        parser.exit(2, "Invalid or inaccessible audit directory\n")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
