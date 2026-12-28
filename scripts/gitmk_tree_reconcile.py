"""Resolve legacy GitMK commit IDs to verified Git trees without fetching or checking out code."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import subprocess

from .gitmk_catalog import REPO, SHA, validate
from .gitmk_companions import file_kind
from .skill_static_audit import _read

ROOT = Path(__file__).resolve().parents[1]
MAX_OBJECT = 2_000_000
MAX_ENTRIES = 50_000


def git(directory, *args, data=None):
    """Use an explicitly supplied bare object database, never lazy-fetch or run hooks."""
    env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "WINDIR") if k in os.environ}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0")
    result = subprocess.run(["git", "--no-replace-objects", "--git-dir", str(directory), *args],
                            input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            env=env, check=True, timeout=60)
    return result.stdout


def object_bytes(directory, kind, oid):
    if not SHA.fullmatch(oid):
        raise ValueError("Invalid object ID")
    size = int(git(directory, "cat-file", "-s", oid))
    if not 0 <= size <= MAX_OBJECT:
        raise ValueError("Object outside size bound")
    data = git(directory, "cat-file", kind, oid)
    check_object(kind, oid, data)
    if len(data) != size:
        raise ValueError("Object size mismatch")
    return data


def check_object(kind, oid, data):
    raw = kind.encode("ascii") + b" " + str(len(data)).encode("ascii") + b"\0" + data
    if hashlib.sha1(raw).hexdigest() != oid:
        raise ValueError("Git object digest mismatch")


def verify_trees(directory, tree_ids):
    """Hash every requested tree object from the local object database."""
    ordered = sorted(set(tree_ids))
    if not ordered or len(ordered) > MAX_ENTRIES or any(not SHA.fullmatch(x) for x in ordered):
        raise ValueError("Invalid tree inventory")
    # Check bounded object sizes before reading the batch payload.
    request = ("\n".join(ordered)+"\n").encode("ascii")
    headers = git(directory, "cat-file", "--batch-check", data=request).splitlines()
    if len(headers) != len(ordered):
        raise ValueError("Incomplete Git object headers")
    total = 0
    for oid, header in zip(ordered, headers):
        fields = header.split(b" ")
        if len(fields)!=3 or fields[:2]!=[oid.encode(),b"tree"]:
            raise ValueError("Missing or unexpected Git tree")
        size = int(fields[2])
        if not 0 <= size <= MAX_OBJECT:
            raise ValueError("Tree outside size bound")
        total += size
    if total > 16_000_000:
        raise ValueError("Tree batch outside size bound")
    data = git(directory, "cat-file", "--batch", data=request)
    offset = 0
    for oid in ordered:
        end = data.find(b"\n", offset)
        if end == -1:
            raise ValueError("Truncated Git object batch")
        fields = data[offset:end].split(b" ")
        if len(fields) != 3 or fields[:2] != [oid.encode(), b"tree"]:
            raise ValueError("Missing or unexpected Git tree")
        size = int(fields[2])
        if not 0 <= size <= MAX_OBJECT:
            raise ValueError("Tree outside size bound")
        start, stop = end+1, end+1+size
        if data[stop:stop+1] != b"\n":
            raise ValueError("Truncated Git tree")
        check_object("tree", oid, data[start:stop])
        offset = stop+1
    if offset != len(data):
        raise ValueError("Unexpected Git object batch suffix")
    return len(ordered)


def native_tree(directory, expected_commit, expected_tree):
    directory = Path(directory).resolve(strict=True)
    if git(directory, "rev-parse", "--is-bare-repository").strip() != b"true":
        raise ValueError("Use an isolated bare object database")
    if git(directory, "cat-file", "-t", expected_commit).strip() != b"commit":
        raise ValueError("Legacy pinned ID is not a commit")
    raw = object_bytes(directory, "commit", expected_commit)
    first = raw.split(b"\n", 1)[0]
    if first != b"tree " + expected_tree.encode("ascii"):
        raise ValueError("Commit tree differs from reconstructed root")
    entries = {}
    listing = git(directory, "ls-tree", "-r", "-t", "-z", expected_tree)
    rows = listing.split(b"\0")
    if rows[-1] != b"" or len(rows) > MAX_ENTRIES:
        raise ValueError("Invalid native tree listing")
    allowed = {"040000":"tree", "100644":"blob", "100755":"blob", "120000":"blob", "160000":"commit"}
    tree_ids = [expected_tree]
    for row in rows[:-1]:
        header, path = row.split(b"\t",1)
        mode, kind, oid = header.decode("ascii").split(" ")
        path = path.decode("utf-8")
        if (path in entries or any(p in {"", ".", ".."} or "\\" in p for p in path.split("/"))
                or allowed.get(mode) != kind or not SHA.fullmatch(oid)):
            raise ValueError("Invalid native tree entry")
        entries[path] = {"mode":mode,"type":kind,"sha":oid}
        if kind == "tree":
            tree_ids.append(oid)
    verified = verify_trees(directory, tree_ids)
    return entries, verified


def reconcile(catalog, companion, repositories):
    validate(catalog)
    if (companion["catalog_source"],companion["catalog_snapshot"]) != (catalog["source"],catalog["snapshot_date"]):
        raise ValueError("Wrong companion snapshot")
    rows = {(r["repo"],r["path"]):r for r in catalog["skills"]}
    records = {(r["repo"],r["path"]):r for r in companion["records"]}
    if set(rows)!=set(records) or len(records)!=len(companion["records"]):
        raise ValueError("Incomplete companion records")
    repos = {r["repo"]:r["tree"] for r in rows.values()}
    if set(repos)!=set(repositories) or set(repos)!=set(companion["tree_checks"]):
        raise ValueError("Incomplete or unexpected repository mapping")
    controls = {}
    for c in companion["controls"]:
        key = c["repo"],c["path"]
        if key in controls or key[0] not in repos:
            raise ValueError("Invalid control scope")
        controls[key] = c
    results = []
    for repo, commit in sorted(repos.items()):
        if not REPO.fullmatch(repo):
            raise ValueError("Invalid repository name")
        historical = companion["tree_checks"][repo]
        tree = historical["reconstructed"]
        if historical["expected"] != commit or not SHA.fullmatch(tree):
            raise ValueError("Pinned snapshot mismatch")
        entries, verified = native_tree(repositories[repo],commit,tree)
        if sum(e["type"]=="tree" for e in entries.values()) != historical["subtree_digests_verified"]:
            raise ValueError("Subtree count changed")
        paths = set()
        for key,row in rows.items():
            if key[0] != repo:
                continue
            record = records[key]
            path = key[1]
            source = entries.get(path,{})
            if (record["tree"] != commit or record["blob"] != row["blob"]
                    or source.get("sha") != row["blob"] or source.get("type") != "blob"):
                raise ValueError("Catalog blob mismatch")
            prefix = path.rsplit("/",1)[0]+"/"
            files = {p:e for p,e in entries.items() if p.startswith(prefix) and p!=path and e["type"]!="tree"}
            paths.update(files)
            if len(files)!=record["companion_count"] or dict(Counter(file_kind(p,e) for p,e in files.items()))!=record["kinds"]:
                raise ValueError("Companion classification mismatch")
        applicable = [c for key,c in controls.items() if key[0]==repo]
        for c in applicable:
            if entries.get(c["path"],{}).get("sha")!=c["blob"]:
                raise ValueError("Control blob mismatch")
        object_types = Counter(git(Path(repositories[repo]).resolve(strict=True),
                                   "cat-file","--batch-all-objects","--batch-check=%(objecttype)").decode("ascii").splitlines())
        if object_types != {"commit":1,"tree":verified}:
            raise ValueError("Expected isolated blobless object database")
        results.append({"repo":repo,"commit":commit,"tree":tree,
                        "legacy_tree_field":"commit","commit_object_verified":True,
                        "local_blob_objects":0,
                        "tree_objects_verified":verified,
                        "tree_positions_verified":historical["subtree_digests_verified"]+1,
                        "tree_entries":len(entries),
                        "catalog_skills_verified":sum(k[0]==repo for k in rows),
                        "companion_paths_reconciled":len(paths),
                        "control_blobs_reconciled":len(applicable)})
    return {"schema":1,"catalog_source":catalog["source"],"catalog_snapshot":catalog["snapshot_date"],
            "repositories":results,"catalog_skills_verified":sum(r["catalog_skills_verified"] for r in results),
            "tree_objects_verified":sum(r["tree_objects_verified"] for r in results),
            "tree_positions_verified":sum(r["tree_positions_verified"] for r in results),
            "companion_paths_reconciled":sum(r["companion_paths_reconciled"] for r in results),
            "control_blobs_reconciled":sum(r["control_blobs_reconciled"] for r in results),
            "root_identity_reconciled":True,"local_blob_objects":0,"companion_content_verified":False,
            "dependency_closure_verified":False,"file_rights_verified":False,
            "runtime_verified":False,"activation":False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repositories",type=Path,required=True,
                        help="Private repository name to bare Git directory JSON map")
    args=parser.parse_args()
    refs=ROOT/"references"
    result=reconcile(_read(refs/"gitmk-skills.json"),
                     _read(refs/"gitmk-companions-2026-12-27.json"),
                     _read(args.repositories.resolve()))
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
