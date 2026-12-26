"""Search a reviewed external Git tree inventory; no download, install or execution."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
REPO = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}/[A-Za-z0-9][A-Za-z0-9_.-]{0,99}\Z")
PATH = re.compile(r"(?:[A-Za-z0-9_.-]+/)+SKILL\.md\Z")
SHA = re.compile(r"[a-f0-9]{40}\Z")
KINDS = {"skills", "agent", "mcp", "library", "application"}
CATEGORIES = {"marketing", "analytics", "frontend", "creative"}

def unique(pairs):
    result = dict(pairs)
    if len(pairs) != len(result):
        raise ValueError("Duplicate JSON key")
    return result

def validate(data):
    if not isinstance(data, dict) or set(data) != {"schema","source","snapshot_date","approval","sources","skills"}:
        raise ValueError("Invalid GitMK schema")
    if data["schema"] != 1 or data["source"] != "gitmk.vercel.app/busca" or data["approval"] != "manual-review-required":
        raise ValueError("Invalid source or approval")
    if not re.fullmatch(r"202[0-9]-[0-9]{2}-[0-9]{2}", data["snapshot_date"]):
        raise ValueError("Invalid snapshot date")
    sources, rows = data["sources"], data["skills"]
    if not isinstance(sources,list) or not 1 <= len(sources) <= 100 or not isinstance(rows,list) or not 1 <= len(rows) <= 5000:
        raise ValueError("Invalid catalog size")
    seen, ids = set(), set()
    for r in sources:
        if set(r) != {"listed_repo","repo","github_id","license","archived","kind","category","existing_reference","existing_agentos_origin"}:
            raise ValueError("Invalid repository shape")
        key = r["repo"].lower()
        if (not REPO.fullmatch(r["repo"]) or not REPO.fullmatch(r["listed_repo"]) or key in seen or
                type(r["github_id"]) is not int or r["github_id"] <= 0 or r["github_id"] in ids or
                (r["license"] is not None and not re.fullmatch(r"[A-Za-z0-9_.+-]{1,50}",r["license"])) or
                type(r["archived"]) is not bool or r["kind"] not in KINDS or r["category"] not in CATEGORIES or
                any(type(r[k]) is not bool for k in ("existing_reference","existing_agentos_origin"))):
            raise ValueError("Invalid repository identity")
        seen.add(key); ids.add(r["github_id"])
    paths, blobset, trees = set(), set(), {}
    names = Counter(r["id"].casefold() for r in rows)
    for r in rows:
        if set(r) != {"repo","tree","id","path","blob","bytes","existing_name","name_collision"}:
            raise ValueError("Invalid skill shape")
        key = (r["repo"].lower(),r["path"].casefold())
        if (r["repo"].lower() not in seen or not PATH.fullmatch(r["path"]) or len(r["path"]) > 300 or
                any(p in (".","..") for p in r["path"].split("/")) or r["id"] != r["path"].split("/")[-2] or
                not SHA.fullmatch(r["tree"]) or not SHA.fullmatch(r["blob"]) or key in paths or r["blob"] in blobset or
                type(r["bytes"]) is not int or not 0 < r["bytes"] <= 1_000_000 or
                type(r["existing_name"]) is not bool or type(r["name_collision"]) is not bool or
                r["name_collision"] != (names[r["id"].casefold()] > 1)):
            raise ValueError("Invalid or duplicate skill reference")
        if trees.setdefault(key[0],r["tree"]) != r["tree"]:
            raise ValueError("Mixed repository tree revisions")
        paths.add(key); blobset.add(r["blob"])
    return data

def load():
    raw = (ROOT / "references/gitmk-skills.json").read_bytes()
    if len(raw) > 2_000_000:
        raise ValueError("Catalog too large")
    return validate(json.loads(raw,object_pairs_hook=unique))

def search(data, query="", limit=50):
    if not isinstance(query,str) or len(query)>100 or type(limit) is not int or not 1<=limit<=100:
        raise ValueError("Invalid query or limit")
    q=query.casefold()
    matches=[r for r in data["skills"] if q in (r["id"]+" "+r["repo"]+" "+r["path"]).casefold()]
    return {"total":len(data["skills"]),"total_matches":len(matches),"results":matches[:limit],
            "approval":"manual-review-required","activation":False,"tier1_verified":False}

def summary(data):
    rows=data["skills"]
    return {"sources":len(data["sources"]),"files":len(rows),"distinct_names":len({r["id"].casefold() for r in rows}),
            "existing_name_rows":sum(r["existing_name"] for r in rows),"name_collision_rows":sum(r["name_collision"] for r in rows),
            "new_sources":sum(not r["existing_reference"] and not r["existing_agentos_origin"] for r in data["sources"]),
            "by_repo":dict(Counter(r["repo"] for r in rows)),"activation":False,"tier1_verified":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--query");p.add_argument("--limit",type=int,default=50)
    a=p.parse_args()
    data=load()
    print(json.dumps(summary(data) if a.query is None else search(data,a.query,a.limit)))

if __name__ == "__main__":
    main()
