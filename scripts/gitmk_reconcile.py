"""Reconcile GitMK reviewed metadata against public skill catalogs; advisory only."""
from collections import Counter, defaultdict
import argparse
import json
import re
from pathlib import Path

from . import gitmk_catalog
from .plugin_distribution import PLUGIN_FILES
from .validate import MODULES

ROOT = Path(__file__).resolve().parents[1]
STOP = {"a", "an", "the", "and", "for", "to", "of", "with", "skill", "skills"}
DIGEST = re.compile(r"[a-f0-9]{64}\Z")

def tokens(name):
    return set(re.findall(r"[a-z0-9]+", name.casefold())) - STOP

def native_names():
    return set(MODULES) | {
        p.split("/")[-2] for p in PLUGIN_FILES if p.endswith("/SKILL.md")
    }

def reconcile(catalog, batches, agentos, native):
    known = {(r["repo"], r["path"]): r for r in catalog["skills"]}
    records, licenses = {}, {}
    for batch in batches:
        if (batch["catalog_source"] != catalog["source"]
                or batch["catalog_snapshot"] != catalog["snapshot_date"]
                or batch["total_catalog"] != len(known)
                or batch["reviewed"] != len(batch["records"])):
            raise ValueError("Snapshot mismatch")
        for row in batch["records"]:
            key = (row["repo"], row["path"])
            if (key in records or key not in known or row["blob"] != known[key]["blob"]
                    or row["integrity_verified"] is not True
                    or not isinstance(row["sha256"], str) or not DIGEST.fullmatch(row["sha256"])):
                raise ValueError("Unverified or duplicate observation")
            records[key] = row
        for row in batch["licenses"]:
            repo = row["repo"]
            if repo in licenses or not any(s["repo"] == repo and s["tree"] == row["tree"] for s in known.values()):
                raise ValueError("Duplicate or unbound root license")
            licenses[repo] = row
    if set(records) != set(known):
        raise ValueError("Incomplete catalog coverage")
    # Identity and digest checks do not establish package equivalence.
    external_names = defaultdict(set)
    external_hashes = defaultdict(set)
    for row in agentos["skills"]:
        external_names[row["id"].casefold()].add("agentos")
        if isinstance(row.get("sha256"), str) and DIGEST.fullmatch(row["sha256"]):
            external_hashes[row["sha256"]].add(row["id"])
    for name in native:
        external_names[name.casefold()].add("native")
    names = Counter(r["id"].casefold() for r in known.values())
    hashes = Counter(row["sha256"] for row in records.values())
    candidate_index = [(name, sources, tokens(name)) for name,sources in sorted(external_names.items())]
    internal_index = [(key, value["id"].casefold(), tokens(value["id"])) for key,value in sorted(known.items())]
    details = []
    for key, row in sorted(records.items()):
        name = known[key]["id"].casefold()
        exact = sorted(external_names.get(name, ()))
        terms = tokens(name)
        close = []
        for other,sources,other_terms in candidate_index:
            if other == name or len(terms & other_terms) < 2:
                continue
            common, union = len(terms & other_terms), len(terms | other_terms)
            if common * 5 >= union * 3:
                close.append({"id":other,"sources":sorted(sources),"score":round(common/union,3)})
        close.sort(key=lambda x:(-x["score"],x["id"]))
        internal = []
        for other_key, other, other_terms in internal_index:
            if other_key == key or other == name or len(terms & other_terms) < 2:
                continue
            common, union = len(terms & other_terms), len(terms | other_terms)
            if common * 5 >= union * 3:
                internal.append({"repo":other_key[0],"path":other_key[1],"score":round(common/union,3)})
        internal.sort(key=lambda x:(-x["score"],x["repo"],x["path"]))
        details.append({"repo":key[0],"path":key[1],"id":name,
                        "same_gitmk_name":names[name]>1,
                        "same_gitmk_content":hashes[row["sha256"]]>1,
                        "exact_name_sources":exact,
                        "agentos_same_content_ids":sorted(external_hashes.get(row["sha256"],())),
                        "lexical_candidates":close[:5],"lexical_candidate_count":len(close),
                        "gitmk_lexical_candidates":internal[:5],"gitmk_lexical_candidate_count":len(internal),
                        "decision":"manual-review-required"})
    signals = Counter(s for row in records.values() for s in row["signals"])
    return {"reviewed":len(records),"total_catalog":len(known),
            "root_license_text_matched":sum(r["root_text_matched"] is True for r in licenses.values()),
            "basic_frontmatter":sum(r["frontmatter_basic"] is True for r in records.values()),
            "name_matches_path":sum(r["name_matches_path"] is True for r in records.values()),
            "same_gitmk_name_rows":sum(r["same_gitmk_name"] for r in details),
            "same_gitmk_content_rows":sum(r["same_gitmk_content"] for r in details),
            "external_exact_name_rows":sum(bool(r["exact_name_sources"]) for r in details),
            "agentos_same_content_rows":sum(bool(r["agentos_same_content_ids"]) for r in details),
            "lexical_candidate_rows":sum(bool(r["lexical_candidates"]) for r in details),
            "lexical_candidate_pairs":sum(r["lexical_candidate_count"] for r in details),
            "gitmk_lexical_candidate_rows":sum(bool(r["gitmk_lexical_candidates"]) for r in details),
            "gitmk_lexical_candidate_pairs":sum(r["gitmk_lexical_candidate_count"] for r in details)//2,
            "signal_counts":dict(sorted(signals.items())),
            "semantic_equivalence_verified":False,"tier1_verified":False,"runtime_verified":False,
            "activation":False,"records":details}

def load_json(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 2_000_000:
        raise ValueError("Invalid snapshot file")
    return json.loads(path.read_bytes(), object_pairs_hook=gitmk_catalog.unique)

def load():
    data = ROOT / "references"
    return reconcile(gitmk_catalog.load(), [load_json(data / ("gitmk-preflight-2026-12-" + day + ".json")) for day in ("26","27")],
                     load_json(data / "agentos-skills.json"), native_names())

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--details", action="store_true")
    args = parser.parse_args()
    report = load()
    if not args.details:
        report.pop("records")
    print(json.dumps(report,indent=2))

if __name__ == "__main__":
    main()
