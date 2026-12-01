"""Discover the built-in instruction catalog without installing or executing skills."""
import argparse
import hashlib
import itertools
import json
import re
import unicodedata

if __package__:
    from .harness import read_instruction
    from .privacy import inspect
    from .route import RULES
    from .validate import ROOT, MODULES
else:
    from harness import read_instruction
    from privacy import inspect
    from route import RULES
    from validate import ROOT, MODULES

EXTRA_TAGS = {
    "master": ("unified", "mestre", "evidence"),
    "quality": ("tests", "testes", "qa", "verification", "qualidade"),
    "orchestrator": ("workflow", "checkpoint", "orquestracao", "planejamento"),
}
METADATA = re.compile(r"^---\nname: ([a-z0-9-]+)\ndescription: ([^\n]+)\n---\n")

def words(value):
    normalized = "".join(c for c in unicodedata.normalize("NFKD", value.casefold())
                         if not unicodedata.combining(c))
    return set(re.findall(r"[a-z0-9]+", normalized))

def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def build(root=ROOT):
    version = read_instruction(root, "VERSION").strip()
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Invalid toolkit version")
    license_text = read_instruction(root, "LICENSE").replace("\r\n", "\n")
    if not license_text.startswith("MIT License\n"):
        raise ValueError("Unreviewed license")
    entries = []
    for module in ("master", *MODULES):
        path = "SKILL.md" if module == "master" else "skills/" + module + "/SKILL.md"
        content = read_instruction(root, path).replace("\r\n", "\n")
        match = METADATA.match(content)
        expected = "hypervideira-skill" if module == "master" else "hypervideira-" + module
        if not match or match.group(1) != expected or inspect(content):
            raise ValueError("Invalid or unsafe catalog instruction")
        tags = sorted(set(RULES.get(module, ())) | set(EXTRA_TAGS.get(module, ())))
        # Compare bodies separately from front matter; normalize whitespace only.
        body = " ".join(content[match.end():].split())
        entries.append({"id": module, "name": expected, "description": match.group(2),
                        "path": path, "tags": tags, "toolkit_version": version,
                        "license": "MIT", "origin": "built_in",
                        "provenance_path": "REFERENCES.md",
                        "sha256": digest(content), "body_sha256": digest(body)})
    if len({item["name"] for item in entries}) != len(entries):
        raise ValueError("Duplicate skill name")
    return entries

def search(entries, query):
    if not isinstance(query, str) or not query.strip() or len(query) > 200:
        raise ValueError("Invalid search")
    terms = words(query)
    if not terms:
        raise ValueError("Invalid search")
    matches = []
    for entry in entries:
        indexed = words(" ".join([entry["id"], entry["name"], entry["description"], *entry["tags"]]))
        score = len(terms & indexed)
        if score:
            matches.append((score, entry))
    return [entry for _, entry in sorted(matches, key=lambda row: (-row[0], row[1]["id"]))]

def overlap(entries):
    exact, shared = [], []
    for left, right in itertools.combinations(entries, 2):
        pair = [left["id"], right["id"]]
        if left["body_sha256"] == right["body_sha256"]:
            exact.append(pair)
        common = sorted(set(left["tags"]) & set(right["tags"]))
        if common:
            shared.append({"modules": pair, "shared_tags": common})
    return {"identical_normalized_bodies": exact, "shared_routing_tags": shared,
            "semantic_equivalence_verified": False, "automatic_removal": False}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--search")
    group.add_argument("--overlap", action="store_true")
    args = parser.parse_args(argv)
    try:
        entries = build()
        result = {"schema": 1, "network_access": False, "installed": False,
                  "automatic_execution": False}
        if args.overlap:
            result.update(overlap(entries))
        else:
            selected = search(entries, args.search) if args.search is not None else entries
            result.update(count=len(selected), entries=selected)
    except (OSError, ValueError):
        parser.exit(2, "Invalid catalog source or search\n")
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0
