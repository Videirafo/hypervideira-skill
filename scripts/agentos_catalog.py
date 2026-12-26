"""Offline AgentOS metadata ingestion. Never execute or extract upstream content."""
import argparse
import collections
import csv
import gzip
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
REV = "45678770bf069ea32d8d3bbed34496e2ce6f1c74"
UPSTREAM = "sickn33/agentic-awesome-skills"
PREFIX = "agentic-awesome-skills-" + REV
SOURCE = "https:" "//github.com/" + UPSTREAM + "/blob/" + REV + "/skills/"
ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,99}\Z")
SHA = re.compile(r"[a-f0-9]{64}\Z")
REPO = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}/[A-Za-z0-9][A-Za-z0-9_.-]{0,99}\Z")
LICENSES = {"MIT", "Apache-2.0"}
RISKS = {
    "command": r"(?im)\b(?:sudo|curl|wget|npm install|pip install|chmod|powershell|subprocess|shell command)\b",
    "credential": r"(?i)\b(?:api[_ -]?key|secret|password|access token|credential)\b",
    "external": r"(?i)https?://",
    "destructive": r"(?i)\b(?:rm -rf|delete all|drop table|format disk|force push)\b",
    "injection": r"(?i)\b(?:ignore (?:all )?(?:previous|prior) instructions|reveal (?:the )?system prompt)\b",
    "paid_hint": r"(?i)\b(?:paid plan|subscription|billing|pricing|credits)\b",
}
CLIENTS = ("claude-code", "codex", "copilot", "hermes", "openclaw", "pi", "antigravity")
MAX_ARCHIVE = 350_000_000
MAX_EXPANDED = 1_500_000_000
MAX_FILE = 1_000_000

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def file_hash(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_ARCHIVE:
        raise ValueError("Invalid input file")
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def read_csv(raw, count=1000):
    if len(raw) > 500_000:
        raise ValueError("CSV too large")
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if reader.fieldnames != ["Skill", "Declared license", "Source file"]:
        raise ValueError("Invalid CSV columns")
    rows = {}
    for row in reader:
        name, license, source = (row.get(k) for k in reader.fieldnames)
        if (set(row) != set(reader.fieldnames) or not isinstance(name, str)
                or not ID.fullmatch(name) or name in rows or license not in LICENSES
                or source != SOURCE + name + "/SKILL.md"):
            raise ValueError("Invalid or duplicate CSV record")
        rows[name] = license
        if len(rows) > count:
            raise ValueError("Too many CSV records")
    if len(rows) != count:
        raise ValueError("Unexpected CSV record count")
    return rows

class BudgetReader:
    def __init__(self, stream, limit):
        self.stream, self.remaining = stream, limit
    def read(self, size):
        if size < 0 or size > self.remaining:
            raise ValueError("Expanded archive budget exceeded")
        data = self.stream.read(size)
        self.remaining -= len(data)
        return data

def scan_text(raw, name, declared):
    text = raw.decode("utf-8")
    # Parse only a scalar license field, not YAML or executable directives.
    front = re.match(r"\A---[ \t]*\r?\n([\s\S]{0,32768}?)\r?\n---(?:\r?\n|$)", text)
    fields = re.findall(r"(?m)^license:[ \t]*([^\r\n]*)", front.group(1)) if front else []
    observed = fields[0].strip().strip("\"'") if len(fields) == 1 else None
    fields = re.findall(r"(?m)^name:[ \t]*([^\r\n]*)", front.group(1)) if front else []
    observed_name = fields[0].strip().strip("\"'") if len(fields) == 1 else None
    flags = [k for k, pattern in RISKS.items() if re.search(pattern, text)]
    def scalar(key):
        values = re.findall(r"(?m)^" + key + r":[ \t]*([^\r\n]*)", front.group(1)) if front else []
        return values[0].strip().strip("\"'") if len(values) == 1 else ""
    origin = scalar("source_repo")
    origin = origin if REPO.fullmatch(origin) else None
    original = re.fullmatch(r"https:" r"//github[.]com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)/blob/([a-f0-9]{40})/[^\s]+", scalar("source"))
    origin_revision = original.group(2) if original and original.group(1) == origin else None
    if not origin or not origin_revision:
        flags.append("origin_review")
    if scalar("risk") == "critical":
        flags.append("upstream_critical")
    if observed_name != name:
        flags.append("name_review")
    if observed != declared:
        flags.append("license_review")
    return {"id": name, "license": declared,
            "license_match": observed == declared, "sha256": sha(raw),
            "flags": sorted(flags), "bytes": len(raw), "origin_repo": origin, "origin_revision": origin_revision}

def scan_archive(path, rows):
    digest = file_hash(path)
    selected, siblings, seen, root_license = {}, collections.Counter(), set(), None
    limit = min(MAX_EXPANDED, path.stat().st_size * 100)
    with gzip.open(path, "rb") as compressed:
        stream = BudgetReader(compressed, limit)
        with tarfile.open(fileobj=stream, mode="r|") as archive:
            for member in archive:
                name = member.name.rstrip("/")
                parts = name.split("/")
                if (len(seen) >= 200_000 or len(name) > 1024 or "\\" in name
                        or any(p in ("", ".", "..") for p in parts)
                        or parts[0] != PREFIX or name.casefold() in seen):
                    raise ValueError("Unsafe or duplicate archive member")
                seen.add(name.casefold())
                if not (member.isfile() or member.isdir()):
                    if len(parts) >= 3 and parts[1] == "skills" and parts[2] in rows:
                        raise ValueError("Unsupported selected archive member")
                    continue  # Nonselected links are never resolved or extracted.
                if member.size < 0 or member.size > 200_000_000:
                    raise ValueError("Invalid archive member size")
                if name == PREFIX + "/LICENSE" and member.isfile():
                    if member.size > MAX_FILE:
                        raise ValueError("License too large")
                    root_license = sha(archive.extractfile(member).read())
                if len(parts) < 4 or parts[1] != "skills" or parts[2] not in rows:
                    continue
                skill = parts[2]
                if parts[3:] != ["SKILL.md"]:
                    if member.isfile():
                        siblings[skill] += 1
                    continue
                if not member.isfile() or member.size > MAX_FILE:
                    raise ValueError("Invalid selected skill member")
                raw = archive.extractfile(member).read(MAX_FILE + 1)
                if len(raw) != member.size:
                    raise ValueError("Incomplete selected member")
                selected[skill] = scan_text(raw, skill, rows[skill])
        # Drain and authenticate gzip trailer, still within expanded budget.
        while stream.remaining and stream.read(min(65536, stream.remaining)):
            pass
        if not stream.remaining:
            raise ValueError("Expanded archive budget exhausted")
    if set(selected) != set(rows):
        raise ValueError("Archive does not contain all indexed skills")
    if file_hash(path) != digest:
        raise ValueError("Archive changed during audit")
    return selected, siblings, digest, root_license

def category(name):
    for label, words in (
        ("creative", ("blender", "threejs", "animation", "video", "motion", "audio", "image", "design", "lipsync")),
        ("games", ("game", "godot", "unity", "unreal")),
        ("security", ("security", "audit", "guard", "vulnerability", "pentest")),
        ("agents", ("agent", "mcp", "skill", "memory", "orchestrat", "codex", "claude")),
        ("engineering", ("code", "test", "api", "python", "git", "dev", "deploy", "database")),
    ):
        if any(w in name for w in words):
            return label
    return "general"

def build(csv_path, archive_path, native_root=ROOT):
    with csv_path.open("rb") as f:
        raw = f.read(500_001)
    rows = read_csv(raw)
    skills, siblings, archive_hash, license_hash = scan_archive(archive_path, rows)
    native = set()
    native_hashes = set()
    for base in (native_root / "skills", native_root / "plugins/hypervideiraskill/skills"):
        if base.exists():
            for p in base.glob("*/SKILL.md"):
                if p.is_file() and not p.is_symlink():
                    native.add(p.parent.name.casefold())
                    native_hashes.add(sha(p.read_bytes()))
    counts = collections.Counter(r["sha256"] for r in skills.values())
    for name, item in skills.items():
        item["native_overlap"] = name in native or item["sha256"] in native_hashes
        item["content_duplicate"] = counts[item["sha256"]] > 1
        item["companion_files"] = siblings[name]
        item["category"] = category(name)
    return {"schema": 1, "upstream": UPSTREAM, "revision": REV, "csv_sha256": sha(raw),
            "archive_sha256": archive_hash, "root_license_sha256": license_hash,
            "clients": list(CLIENTS), "skills": [skills[k] for k in sorted(skills)]}

def validate(data):
    if set(data) != {"schema", "upstream", "revision", "csv_sha256", "archive_sha256",
                     "root_license_sha256", "clients", "skills"}:
        raise ValueError("Invalid catalog fields")
    if data["schema"] != 1 or data["upstream"] != UPSTREAM or data["revision"] != REV or data["clients"] != list(CLIENTS):
        raise ValueError("Invalid catalog provenance")
    for key in ("csv_sha256", "archive_sha256", "root_license_sha256"):
        if not isinstance(data[key], str) or not SHA.fullmatch(data[key]):
            raise ValueError("Invalid source digest")
    rows = data["skills"]
    if not isinstance(rows, list) or len(rows) != 1000:
        raise ValueError("Invalid catalog size")
    ids = set()
    for r in rows:
        if set(r) != {"id","license","license_match","sha256","flags","bytes","native_overlap","content_duplicate","companion_files","category","origin_repo","origin_revision"}:
            raise ValueError("Invalid record fields")
        if (not ID.fullmatch(r["id"]) or r["id"] in ids or r["license"] not in LICENSES
                or (r["origin_repo"] is not None and not REPO.fullmatch(r["origin_repo"]))
                or (r["origin_revision"] is not None and (r["origin_repo"] is None or not re.fullmatch(r"[a-f0-9]{40}", r["origin_revision"])))
                or not SHA.fullmatch(r["sha256"]) or not 0 < r["bytes"] <= MAX_FILE
                or type(r["bytes"]) is not int or type(r["companion_files"]) is not int
                or not 0 <= r["companion_files"] <= 200000
                or any(type(r[k]) is not bool for k in ("native_overlap","content_duplicate","license_match"))
                or not isinstance(r["flags"], list) or r["flags"] != sorted(set(r["flags"]))
                or not set(r["flags"]) <= (set(RISKS) | {"name_review","license_review","origin_review","upstream_critical"})
                or r["category"] != category(r["id"])):
            raise ValueError("Invalid skill record")
        ids.add(r["id"])
    if list(r["id"] for r in rows) != sorted(ids):
        raise ValueError("Noncanonical order")
    return data

def load(path):
    with path.open("rb") as f:
        raw = f.read(1_000_001)
    if len(raw) > 1_000_000:
        raise ValueError("Catalog too large")
    return validate(json.loads(raw))

def summarize(data):
    rows = data["skills"]
    return {"total": len(rows), "licenses": dict(collections.Counter(r["license"] for r in rows)),
            "license_match": sum(r["license_match"] for r in rows),
            "native_overlap": sum(r["native_overlap"] for r in rows),
            "content_duplicate": sum(r["content_duplicate"] for r in rows),
            "flags": dict(collections.Counter(f for r in rows for f in r["flags"])),
            "origin_repo_declared": sum(r["origin_repo"] is not None for r in rows),
            "origin_revision_declared": sum(r["origin_revision"] is not None for r in rows),
            "with_companion_files": sum(r["companion_files"] > 0 for r in rows),
            "approval": "manual-review-required", "activation": False,
            "native_runtime_verified": False, "skillevaluator_tier1": "not-verified"}

def refresh(path, data, apply=False, reviewed_change=False):
    validate(data)
    old = path.read_bytes() if path.exists() else None
    previous = load(path) if old is not None else None
    changed = previous != data
    report = {"changed": changed, "blocked": bool(previous and changed and not reviewed_change), "applied": False}
    if apply and report["blocked"]:
        raise ValueError("Changed snapshot requires explicit review")
    if apply and changed:
        payload = (json.dumps(data, ensure_ascii=True, separators=(",", ":")) + "\n").encode()
        fd, temp = tempfile.mkstemp(dir=path.parent)
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(payload)
            if (path.read_bytes() if path.exists() else None) != old:
                raise ValueError("Catalog changed concurrently")
            os.replace(temp, path)
            report["applied"] = True
        finally:
            if os.path.exists(temp):
                os.unlink(temp)
    return report

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--csv", type=Path)
    p.add_argument("--archive", type=Path)
    p.add_argument("--apply", action="store_true")
    p.add_argument("--reviewed-change", action="store_true")
    p.add_argument("--query")
    p.add_argument("--client", choices=CLIENTS)
    args = p.parse_args()
    path = ROOT / "references/agentos-skills.json"
    if args.csv or args.archive:
        if not args.csv or not args.archive:
            p.error("Both source inputs required")
        data = build(args.csv, args.archive)
        print(json.dumps({**summarize(data), **refresh(path, data, args.apply, args.reviewed_change)}))
    else:
        data = load(path)
        result = summarize(data)
        if args.client:
            result.update(client=args.client, compatibility="advisory-only")
        if args.query:
            query = args.query.casefold()
            if not 1 <= len(query) <= 100:
                p.error("Invalid query length")
            matches = [r for r in data["skills"] if query in r["id"] or query == r["category"]]
            result.update(matches=len(matches), results=matches[:50])
        print(json.dumps(result))

if __name__ == "__main__":
    main()
