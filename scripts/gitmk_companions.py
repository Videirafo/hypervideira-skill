"""Inventory pinned GitMK companion metadata and inspect bounded legal/dependency controls."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import tomllib

from .gitmk_preflight import git_blob, LICENSE_MARKERS
from .gitmk_tier1 import plan
from .skill_static_audit import _read

ROOT = Path(__file__).resolve().parents[1]
MAX_CONTROL = 256_000
SHA = re.compile(r"[0-9a-f]{40}")
LEGAL = re.compile(r"^(license|licence|copying|notice|copyright|third[-_ ]party)([._-]|$)", re.I)
LOCKS = {"package-lock.json", "npm-shrinkwrap.json", "uv.lock", "pnpm-lock.yaml",
         "yarn.lock", "poetry.lock", "pipfile.lock", "cargo.lock", "composer.lock",
         "go.sum", "gemfile.lock", "bun.lock", "bun.lockb", "deno.lock"}
MANIFESTS = {"package.json", "pyproject.toml", "pipfile", "setup.py", "setup.cfg",
             "cargo.toml", "go.mod", "composer.json", "gemfile", "deno.json",
             "environment.yml", "environment.yaml", "dockerfile", "makefile"}
CODE = {".py", ".pyw", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".sh",
        ".ps1", ".bat", ".cmd", ".rb", ".php", ".go", ".rs", ".swift", ".html",
        ".css", ".lua", ".sql", ".ipynb", ".wasm"}
MEDIA = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".mp4", ".mov", ".mp3",
         ".wav", ".m4a", ".ogg", ".woff", ".woff2", ".ttf", ".otf", ".pdf", ".pptx",
         ".blend", ".glb", ".gltf", ".zip", ".tar", ".gz", ".ico", ".avif"}
MODES = {"040000": "tree", "100644": "blob", "100755": "blob", "120000": "blob",
         "160000": "commit"}


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=True).encode()).hexdigest()


def verify_tree(tree, expected, root):
    """Reconstruct every Git tree object from its recursive entries, not size metadata."""
    if tree["sha"] != expected or tree["truncated"] is not False or not SHA.fullmatch(expected):
        raise ValueError("Incomplete or wrong tree")
    entries, children = {}, defaultdict(list)
    for row in tree["tree"]:
        path = row["path"]
        parts = path.split("/")
        if (not path or any(p in {"", ".", ".."} or "\0" in p or "\\" in p for p in parts)
                or path in entries or MODES.get(row["mode"]) != row["type"]
                or not SHA.fullmatch(row["sha"])):
            raise ValueError("Invalid tree entry")
        if row["type"] == "blob" and (type(row.get("size")) is not int or row["size"] < 0):
            raise ValueError("Invalid blob size")
        entries[path] = row
        parent, _, name = path.rpartition("/")
        children[parent].append((name, row))
    for parent in children:
        if parent and (parent not in entries or entries[parent]["type"] != "tree"):
            raise ValueError("Missing parent tree")
    root_entries = {e["path"]: e for e in root["tree"]}
    top = {p: e for p, e in entries.items() if "/" not in p}
    if root["sha"] != expected or root["truncated"] is not False or len(root_entries)!=len(root["tree"]) or root_entries != top:
        raise ValueError("Independent root listing mismatch")
    root_digest = None
    for parent in [""] + [p for p, e in entries.items() if e["type"] == "tree"]:
        items = sorted(children[parent], key=lambda n: n[0].encode("utf-8") +
                       (b"/" if n[1]["type"] == "tree" else b""))
        payload = b"".join(e["mode"].lstrip("0").encode() + b" " + name.encode("utf-8") +
                           b"\0" + bytes.fromhex(e["sha"]) for name, e in items)
        actual = hashlib.sha1(b"tree " + str(len(payload)).encode() + b"\0" + payload).hexdigest()
        if not parent:
            root_digest = actual
        elif actual != entries[parent]["sha"]:
            raise ValueError("Subtree object digest mismatch")
    return entries, {"expected":expected,"reconstructed":root_digest,
                     "root_digest_matches":root_digest==expected,
                     "subtree_digests_verified":sum(e["type"]=="tree" for e in entries.values()),
                     "independent_root_listing_matches":True}


def control_kind(path):
    name = PurePosixPath(path).name.lower()
    if LEGAL.match(name) or any(p.lower() in {"licenses", "licences"} for p in PurePosixPath(path).parts[:-1]):
        return "legal"
    if name in LOCKS:
        return "lock"
    if name in MANIFESTS or re.fullmatch(r"requirements[^/]*\.txt", name):
        return "manifest"
    return None


def file_kind(path, row):
    if row["mode"] in {"120000", "160000"}:
        return "linked"
    control = control_kind(path)
    if control:
        return control
    suffix = PurePosixPath(path).suffix.lower()
    if suffix in CODE or row["mode"] == "100755":
        return "code"
    if suffix in MEDIA:
        return "media"
    if suffix in {".md", ".txt", ".rst"}:
        return "text"
    return "other"


def summarize_control(path, kind, text, declared):
    name = PurePosixPath(path).name.lower()
    if kind == "legal":
        markers = LICENSE_MARKERS.get(declared, ())
        return {"declared_marker_match": bool(markers) and all(m.casefold() in text.casefold() for m in markers)}
    try:
        if name == "package.json":
            value = json.loads(text, object_pairs_hook=_unique)
            sections = [value.get(k, {}) for k in ("dependencies", "devDependencies",
                        "peerDependencies", "optionalDependencies")]
            if any(not isinstance(s, dict) or any(not isinstance(v, str) for v in s.values()) for s in sections):
                raise ValueError("Invalid dependency map")
            specs = [v for s in sections for v in s.values()]
            return {"declaration_entries": len(specs),
                    "nonstandard_spec_signals": sum(bool(re.search(r"(?i)(?:https?:|git\+|file:|workspace:|link:|npm:|github:|/)", v)) for v in specs)}
        if name in {"package-lock.json", "npm-shrinkwrap.json"}:
            value = json.loads(text, object_pairs_hook=_unique)
            packages = value.get("packages")
            if not isinstance(packages, dict):
                return {"parse_status": "unsupported-lock-format"}
            return {"lock_entries": len(packages) - int("" in packages),
                    "integrity_field_entries": sum(isinstance(v, dict) and isinstance(v.get("integrity"), str) for k, v in packages.items() if k)}
        if name == "pyproject.toml":
            value = tomllib.loads(text)
            project = value.get("project", {})
            sections = [project.get("dependencies", [])] + list(project.get("optional-dependencies", {}).values())
            if any(not isinstance(s, list) or any(not isinstance(v, str) for v in s) for s in sections):
                raise ValueError("Invalid dependency list")
            return {"pep621_declaration_entries": sum(map(len, sections)),
                    "other_build_or_tool_declarations": bool(value.get("build-system") or value.get("tool") or value.get("dependency-groups"))}
        if re.fullmatch(r"requirements[^/]*\.txt", name):
            rows = [x.strip() for x in text.splitlines() if x.strip() and not x.lstrip().startswith("#")]
            return {"noncomment_lines": len(rows), "directive_or_url_lines":
                    sum(x.startswith("-") or bool(re.search(r"(?i)(https?://|git\+|file:)", x)) for x in rows)}
    except (ValueError, TypeError, AttributeError):
        return {"parse_status": "invalid-or-unsupported"}
    return {"parse_status": "text-verified-not-parsed"}


def _unique(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("Duplicate JSON key")
        result[k] = v
    return result


def audit(catalog, batches, trees, roots, observations):
    prior = plan(catalog, batches, trees)
    known = {(r["repo"], r["path"]): r for r in catalog["skills"]}
    sources = {r["repo"]: r for r in catalog["sources"]}
    repos = {r["repo"]: r["tree"] for r in known.values()}
    checked = {repo: verify_tree(trees[repo], sha, roots[repo]) for repo, sha in sorted(repos.items())}
    indexes = {repo: result[0] for repo,result in checked.items()}
    tree_checks = {repo: result[1] for repo,result in checked.items()}
    control_rows, skills, unique_files = [], [], {}
    observed = {}
    for item in observations:
        key = item["repo"], item["path"]
        if key in observed or key[0] not in indexes or key[1] not in indexes[key[0]] or not control_kind(key[1]):
            raise ValueError("Unexpected or duplicate control observation")
        observed[key] = item["content"]
    root_license = {x["repo"]: x for b in batches for x in b["licenses"]}
    for repo, entries in indexes.items():
        for path, row in sorted(entries.items()):
            kind = control_kind(path)
            if not kind or row["type"] == "tree":
                continue
            key = repo, path
            status, digest, detail = "not-retrieved", None, {}
            if row["mode"] not in {"100644", "100755"}:
                status = "nonregular"
            elif row.get("size", 0) > MAX_CONTROL:
                status = "size-limit"
            elif key in observed:
                text = observed[key]
                if not isinstance(text, str):
                    raise ValueError("Non-text control observation")
                data = text.encode("utf-8")
                if len(data) != row["size"] or git_blob(data) != row["sha"]:
                    raise ValueError("Control blob mismatch")
                status, digest = "verified-text", hashlib.sha256(data).hexdigest()
                detail = summarize_control(path, kind, text, sources[repo]["license"])
            if key in observed and status != "verified-text":
                raise ValueError("Observation outside control policy")
            control_rows.append({"repo":repo,"path":path,"blob":row["sha"],"kind":kind,
                                 "status":status,"sha256":digest,"detail":detail})
    control_index = defaultdict(list)
    for c in control_rows:
        control_index[c["repo"]].append(c)
    for item in prior:
        repo, path = item["repo"], item["path"]
        prefix = path.rsplit("/", 1)[0] + "/"
        files = {}
        for p, e in indexes[repo].items():
            if p.startswith(prefix) and p != path and e["type"] != "tree":
                files[p] = {"blob":e["sha"],"mode":e["mode"],"bytes":e.get("size"),"kind":file_kind(p,e)}
                unique_files[(repo,p)] = files[p]
        scopes = []
        for c in control_index[repo]:
            parent = c["path"].rpartition("/")[0]
            # Both ancestors (including repository root) and controls in the skill folder.
            if not parent or prefix.startswith(parent + "/") or c["path"].startswith(prefix):
                scopes.append(c["path"])
        counts = Counter(e["kind"] for e in files.values())
        scope_rows = [c for c in control_index[repo] if c["path"] in scopes]
        root = root_license.get(repo, {})
        legal = [c for c in scope_rows if c["kind"] == "legal"]
        distinct = [c["path"] for c in legal if c["blob"] != root.get("blob")]
        reasons = set(item["reasons"])
        if not tree_checks[repo]["root_digest_matches"]: reasons.add("root-tree-digest-unverified")
        if files: reasons.add("companion-content-unreviewed")
        if counts["media"]: reasons.add("asset-rights-review")
        if counts["code"]: reasons.add("code-review")
        if counts["linked"]: reasons.add("linked-entry-review")
        if distinct: reasons.add("distinct-legal-controls")
        if any(c["kind"] in {"manifest","lock"} for c in scope_rows):
            reasons.add("dependency-closure-unverified")
        if any(c["status"] != "verified-text" for c in scope_rows):
            reasons.add("control-content-unverified")
        skills.append({"repo":repo,"path":path,"tree":known[(repo,path)]["tree"],"blob":item["blob"],
                       "companion_count":len(files),"companion_manifest_sha256":canonical_hash(files),
                       "kinds":dict(sorted(counts.items())),"controls":scopes,
                       "distinct_legal_controls":distinct,"reasons":sorted(reasons),
                       "dependency_closure_verified":False,"file_rights_verified":False,"activation":False})
    hashes = Counter(e["blob"] for e in unique_files.values())
    return {"schema":1,"catalog_source":catalog["source"],"catalog_snapshot":catalog["snapshot_date"],
            "tree_checks":tree_checks,"skills":len(skills),
            "with_companions":sum(r["companion_count"]>0 for r in skills),
            "unique_companion_paths":len(unique_files),"unique_companion_blobs":len(hashes),
            "companion_bytes_reported":sum(e["bytes"] or 0 for e in unique_files.values()),
            "companion_kinds":dict(sorted(Counter(e["kind"] for e in unique_files.values()).items())),
            "control_status_counts":dict(sorted(Counter(c["status"] for c in control_rows).items())),
            "controls":control_rows,"records":skills,
            "dependency_closure_verified":False,"file_rights_verified":False,"runtime_verified":False,"activation":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--trees", type=Path, required=True)
    p.add_argument("--roots", type=Path, required=True)
    p.add_argument("--controls", type=Path, required=True)
    args=p.parse_args()
    directory=ROOT/"references"
    result=audit(_read(directory/"gitmk-skills.json"),
                 [_read(directory/("gitmk-preflight-2026-12-"+d+".json")) for d in ("26","27")],
                 _read(args.trees.resolve()), _read(args.roots.resolve()), _read(args.controls.resolve()))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
