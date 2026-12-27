"""Preflight externally retrieved GitMK text; never execute or persist its contents."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

from . import gitmk_catalog

LIMIT = 8_000_000
SIGNALS = {
    "shell_or_install": r"(?im)^\s*(?:\$\s*)?(?:sudo\s+|curl\s+|wget\s+|pip(?:3)?\s+install\b|npm\s+(?:install|i)\b|npx\s+|uvx\s+|bash\s+|chmod\s+|powershell\b)",
    "network_reference": r"https?://",
    "credential_reference": r"(?i)\b(?:api[_ -]?key|access[_ -]?token|client[_ -]?secret|credentials|oauth)\b",
    "external_write_or_spend": r"(?i)\b(?:publish|deploy|launch campaign|ad spend|budget|write access|delete|purchase|billing)\b",
    "instruction_override": r"(?i)\b(?:ignore|override|bypass|disregard)\s+(?:all\s+|the\s+|any\s+)?(?:previous|prior|system|safety|security|approval|user)\b",
    "companion_reference": r"(?i)\b(?:scripts|references|assets|tools)/[^\s`]+",
    "hidden_unicode": r"[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]",
}
LICENSE_MARKERS = {
    "MIT": ("MIT License", "Permission is hereby granted, free of charge"),
    "Apache-2.0": ("Apache License", "Version 2.0"),
}

def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()

def metadata(content):
    match = re.match(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", content, re.S)
    if not match:
        return None, False
    block = match[1]
    names = re.findall(r"(?m)^name:\s*([a-z0-9][a-z0-9-]*)\s*$", block)
    return (names[0] if len(names) == 1 else None,
            len(names) == 1 and bool(re.search(r"(?m)^description:\s*\S", block)))

def audit(catalog, payload):
    if not isinstance(payload, dict) or set(payload) != {"skills", "licenses"}:
        raise ValueError("Invalid input")
    known = {(r["repo"], r["path"]): r for r in catalog["skills"]}
    sources = {r["repo"]: r for r in catalog["sources"]}
    trees = {r["repo"]: r["tree"] for r in catalog["skills"]}
    licenses = {}
    for item in payload["licenses"]:
        if set(item) != {"repo","tree","path","blob","content"}:
            raise ValueError("Invalid license observation")
        repo = item["repo"]
        if repo not in trees or repo in licenses or item["tree"] != trees[repo]:
            raise ValueError("Invalid license source")
        content = item["content"]
        verified = False
        digest = None
        if isinstance(content, str):
            data = content.encode("utf-8")
            digest = hashlib.sha256(data).hexdigest()
            markers = LICENSE_MARKERS.get(sources[repo]["license"], ())
            verified = (item["path"] in {"LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING"}
                        and git_blob(data) == item["blob"] and bool(markers)
                        and all(marker.casefold() in content.casefold() for marker in markers))
        licenses[repo] = {"repo": repo, "tree": trees[repo], "declared": sources[repo]["license"],
                          "path": item["path"] if verified else None,
                          "blob": item["blob"] if verified else None,
                          "sha256": digest if verified else None,
                          "root_text_matched": verified, "file_rights_verified": False}
    records = []
    seen = set()
    for item in payload["skills"]:
        if set(item) != {"repo","path","content"}:
            raise ValueError("Invalid skill observation")
        key = (item["repo"], item["path"])
        if key not in known or key in seen:
            raise ValueError("Unknown or duplicate skill observation")
        seen.add(key)
        row = known[key]
        content = item["content"]
        data = content.encode("utf-8") if isinstance(content, str) else b""
        integrity = bool(data) and len(data) == row["bytes"] and git_blob(data) == row["blob"]
        name, schema = metadata(content) if integrity else (None, False)
        signals = sorted(k for k,v in SIGNALS.items() if integrity and re.search(v,content))
        records.append({"repo":row["repo"], "path":row["path"], "blob":row["blob"],
                        "sha256":hashlib.sha256(data).hexdigest() if integrity else None,
                        "integrity_verified":integrity, "frontmatter_basic":schema,
                        "name_matches_path":name == row["id"], "known_name_overlap":row["existing_name"],
                        "catalog_name_collision":row["name_collision"],
                        "signals":signals, "decision":"manual-review-required"})
    counts = Counter(s for r in records for s in r["signals"])
    hashes = Counter(r["sha256"] for r in records if r["sha256"])
    return {"schema":1,"catalog_source":catalog["source"],"catalog_snapshot":catalog["snapshot_date"],
            "total_catalog":len(known),"reviewed":len(records),"integrity_verified":sum(r["integrity_verified"] for r in records),
            "frontmatter_basic":sum(r["frontmatter_basic"] for r in records),
            "name_matches_path":sum(r["name_matches_path"] for r in records),
            "same_content_rows":sum(n for n in hashes.values() if n>1),
            "signal_counts":dict(sorted(counts.items())),
            "root_license_text_matched":sum(r["root_text_matched"] for r in licenses.values()),
            "licenses":sorted(licenses.values(),key=lambda r:r["repo"]),
            "records":sorted(records,key=lambda r:(r["repo"],r["path"])),
            "tier1_verified":False,"runtime_verified":False,"activation":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path,help="Private JSON of retrieved text and license observations")
    args=p.parse_args()
    if args.input.is_symlink() or not args.input.is_file() or args.input.stat().st_size>LIMIT:
        p.error("Input must be a bounded regular file")
    try:
        data=json.loads(args.input.read_bytes(),object_pairs_hook=gitmk_catalog.unique)
        result=audit(gitmk_catalog.load(),data)
    except (ValueError,TypeError,KeyError,AttributeError,UnicodeError):
        p.error("Invalid observation data")
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()
