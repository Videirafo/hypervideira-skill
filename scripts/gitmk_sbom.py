"""Build a bounded, offline GitMK dependency inventory from verified control blobs."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import tomllib
from urllib.parse import quote

from .gitmk_preflight import git_blob
from .gitmk_catalog import validate, unique
from .skill_static_audit import _read

ROOT = Path(__file__).resolve().parents[1]
MAX_BLOB = 1_200_000
NAME = re.compile(r"(?:@[A-Za-z0-9_.-]+/)?[A-Za-z0-9][A-Za-z0-9_.-]{0,150}")
VERSION = re.compile(r"[0-9][A-Za-z0-9.+!_-]{0,100}")
LICENSE = re.compile(r"[A-Za-z0-9][A-Za-z0-9 .()+-]{0,120}")
SECTIONS = ("dependencies","devDependencies","peerDependencies","optionalDependencies")


def identity(ecosystem, name, version):
    if ecosystem == "pypi" and isinstance(name,str):
        name=re.sub(r"[-_.]+","-",name).lower()
    if not isinstance(name,str) or not NAME.fullmatch(name) or not isinstance(version,str) or not VERSION.fullmatch(version):
        raise ValueError("Unsupported package identity")
    return f"pkg:{ecosystem}/{quote(name,safe='/')}@{quote(version,safe='.+!_-')}",name


def example_spec(value):
    """Record only a bounded version constraint, never a URL or raw instruction."""
    if not isinstance(value,str):
        return "unsupported",None
    if re.fullmatch(r"[0-9A-Za-z.*~^<>=!|,+ -]{1,100}",value) and re.search(r"[0-9*]",value):
        return ("exact" if VERSION.fullmatch(value) else "constraint"),value
    return "external-or-unparsed",None


def direct(ecosystem,name,value,scope):
    if ecosystem=="pypi":
        name=re.sub(r"[-_.]+","-",name).lower()
    if not NAME.fullmatch(name):
        raise ValueError("Unsupported declared dependency name")
    kind,spec=example_spec(value)
    return {"ecosystem":ecosystem,"name":name,"scope":scope,"specifier":spec,"specifier_kind":kind}


def python_requirement(text,scope):
    # Conservative PEP 508 name and optional extras. Markers and URLs are not resolved.
    m=re.fullmatch(r"([A-Za-z0-9][A-Za-z0-9_.-]*)(?:\[[A-Za-z0-9_, -]+\])?\s*(.*)",text.strip())
    if not m:
        return None
    suffix=m[2].strip()
    result=direct("pypi",m[1],suffix,scope)
    if not suffix:
        result.update(specifier_kind="unconstrained",specifier=None)
    return result


def declarations(path,text):
    name=PurePosixPath(path).name.lower()
    rows,unsupported=[],0
    if name=="package.json":
        root=json.loads(text,object_pairs_hook=unique)
        for scope in SECTIONS:
            section=root.get(scope,{})
            if not isinstance(section,dict): raise ValueError("Invalid manifest map")
            rows.extend(direct("npm",n,v,scope) for n,v in sorted(section.items()))
    elif name=="pyproject.toml":
        root=tomllib.loads(text)
        project=root.get("project",{})
        sections={"project":project.get("dependencies",[]),"build":root.get("build-system",{}).get("requires",[])}
        sections.update({"optional:"+k:v for k,v in project.get("optional-dependencies",{}).items()})
        sections.update({"group:"+k:v for k,v in root.get("dependency-groups",{}).items()})
        for scope,requirements in sorted(sections.items()):
            if not isinstance(requirements,list): raise ValueError("Invalid dependency list")
            for value in requirements:
                row=python_requirement(value,scope) if isinstance(value,str) else None
                if row is None: unsupported+=1
                else: rows.append(row)
    elif re.fullmatch(r"requirements[^/]*\.txt",name):
        for line in text.splitlines():
            value=line.split("#",1)[0].strip()
            if not value: continue
            row=python_requirement(value,"requirements")
            if row is None: unsupported+=1
            else: rows.append(row)
    else:
        return [],0,"not-parsed"
    return rows,unsupported,"parsed-declarations"


def component(ecosystem,name,version,license_value=None,integrity=False,source="registry-unspecified"):
    purl,name=identity(ecosystem,name,version)
    declared=license_value if isinstance(license_value,str) and LICENSE.fullmatch(license_value) else None
    return {"purl":purl,"ecosystem":ecosystem,"name":name,"version":version,
            "license_declared":declared,"integrity_declared":bool(integrity),"source_kind":source}


def npm_lock(text):
    value=json.loads(text,object_pairs_hook=unique)
    packages=value.get("packages")
    if value.get("lockfileVersion") not in (2,3) or not isinstance(packages,dict) or "" not in packages:
        raise ValueError("Unsupported npm lockfile")
    direct_names={n for section in SECTIONS for n in packages[""].get(section,{})}
    rows=[]; unresolved=0
    for path,entry in packages.items():
        if not path: continue
        if not isinstance(entry,dict): raise ValueError("Invalid npm package entry")
        if entry.get("link") or "version" not in entry:
            unresolved+=1;continue
        if "node_modules/" not in path: raise ValueError("Unsupported npm package path")
        name=entry.get("name",path.rsplit("node_modules/",1)[-1])
        row=component("npm",name,entry["version"],entry.get("license"),
                      isinstance(entry.get("integrity"),str) and entry["integrity"].startswith(("sha512-","sha256-","sha1-")))
        row["direct_name_match"]=name in direct_names
        rows.append(row)
    return rows,unresolved


def uv_lock(text):
    value=tomllib.loads(text)
    if value.get("version")!=1 or not isinstance(value.get("package"),list):
        raise ValueError("Unsupported uv lockfile")
    packages=value["package"]
    direct_names=set()
    for p in packages:
        if not any(k in p.get("source",{}) for k in ("editable","virtual","directory")):
            continue
        groups=[p.get("dependencies",[])]
        for key in ("optional-dependencies","dev-dependencies"):
            mapping=p.get(key,{})
            if not isinstance(mapping,dict):
                raise ValueError("Invalid uv dependency group map")
            groups.extend(mapping.values())
        for dependencies in groups:
            if not isinstance(dependencies,list):
                raise ValueError("Invalid uv dependency group")
            for d in dependencies:
                if not isinstance(d,dict) or not isinstance(d.get("name"),str):
                    raise ValueError("Invalid uv direct dependency")
                direct_names.add(re.sub(r"[-_.]+","-",d["name"]).lower())
    rows=[];unresolved=0
    for p in packages:
        if "registry" not in p.get("source",{}):
            unresolved+=1;continue
        artifacts=([p["sdist"]] if "sdist" in p else [])+p.get("wheels",[])
        row=component("pypi",p["name"],p["version"],integrity=bool(artifacts) and all(
            isinstance(a.get("hash"),str) and re.fullmatch(r"sha256:[0-9a-f]{64}",a["hash"]) for a in artifacts))
        row["direct_name_match"]=row["name"] in direct_names
        rows.append(row)
    return rows,unresolved


def pnpm_lock(text, direct_names):
    """Strict v9 packages-section reader, not a general YAML or dependency-graph parser."""
    lines=text.splitlines()
    if lines.count("lockfileVersion: '9.0'")!=1 or lines.count("packages:")!=1 or lines.count("snapshots:")!=1:
        raise ValueError("Unsupported pnpm lockfile structure")
    start,end=lines.index("packages:")+1,lines.index("snapshots:")
    if end<=start: raise ValueError("Invalid pnpm package section")
    rows=[];seen=set(); current=None
    for line in lines[start:end]:
        if not line.strip(): continue
        if re.fullmatch(r"  (?:'[^']+'|[^ :]+):",line):
            key=line.strip()[:-1].strip("'")
            name,sep,version=key.rpartition("@")
            if not sep or key in seen: raise ValueError("Invalid or duplicate pnpm package")
            seen.add(key)
            current=component("npm",name,version)
            current["direct_name_match"]=name in direct_names
            rows.append(current)
        elif line.startswith("    ") and current is not None and not line.lstrip().startswith(("&","*","!","<<:")):
            if re.match(r"    resolution: \{integrity: sha(?:512|256|1)-[A-Za-z0-9+/=]+(?:,|\})",line):
                current["integrity_declared"]=True
        else:
            raise ValueError("Unsupported pnpm package syntax")
    if not rows: raise ValueError("Empty pnpm packages section")
    return rows,0


def audit(catalog,prior,reconciled,blob_directory):
    validate(catalog)
    if (prior["catalog_source"],prior["catalog_snapshot"])!=(catalog["source"],catalog["snapshot_date"]):
        raise ValueError("Prior audit snapshot mismatch")
    if (reconciled["catalog_source"],reconciled["catalog_snapshot"])!=(catalog["source"],catalog["snapshot_date"]):
        raise ValueError("Reconciliation snapshot mismatch")
    pins={r["repo"]:r["tree"] for r in catalog["skills"]}
    mapping={r["repo"]:r for r in reconciled["repositories"]}
    if set(pins)!=set(mapping) or len(mapping)!=len(reconciled["repositories"]) or reconciled["root_identity_reconciled"] is not True:
        raise ValueError("Incomplete reconciliation")
    for repo,commit in pins.items():
        row=mapping[repo]
        if row["commit"]!=commit or row["tree"]!=prior["tree_checks"][repo]["reconstructed"] or row["commit_object_verified"] is not True:
            raise ValueError("Wrong reconciled pin")
    root=Path(blob_directory).resolve(strict=True)
    controls=prior["controls"]
    if len(controls)!=reconciled["control_blobs_reconciled"] or any(sum(c["repo"]==repo for c in controls)!=row["control_blobs_reconciled"] for repo,row in mapping.items()):
        raise ValueError("Control inventory reconciliation mismatch")
    if len({(c["repo"],c["path"]) for c in controls})!=len(controls):
        raise ValueError("Duplicate control")
    observed=[]; manifests=[]; locks=[]; components={}; legal=[]
    direct_by_repo=defaultdict(set)
    for c in controls:
        if c["repo"] not in mapping or not re.fullmatch(r"[0-9a-f]{40}",c["blob"]):
            raise ValueError("Unexpected control")
        path=root/(c["blob"]+".blob")
        if path.is_symlink() or not path.is_file() or path.stat().st_size>MAX_BLOB:
            raise ValueError("Missing, linked or oversized control")
        data=path.read_bytes()
        if git_blob(data)!=c["blob"]: raise ValueError("Control Git hash mismatch")
        digest=hashlib.sha256(data).hexdigest()
        if c["sha256"] is not None and digest!=c["sha256"]: raise ValueError("Historical SHA-256 mismatch")
        text=data.decode("utf-8")
        meta={k:c[k] for k in ("repo","path","blob","kind")}
        meta.update(sha256=digest,bytes=len(data),tree=mapping[c["repo"]]["tree"])
        observed.append(meta)
        if c["kind"]=="manifest":
            rows,unparsed,status=declarations(c["path"],text)
            direct_by_repo[c["repo"]].update(r["name"] for r in rows if r["ecosystem"]=="npm")
            manifests.append({**meta,"status":status,"unparsed_declarations":unparsed,"declarations":rows})
        elif c["kind"]=="legal":
            markers=[k for k,pattern in (("MIT",r"Permission is hereby granted, free of charge"),
                     ("Apache-2.0",r"Apache License\s+Version 2\.0"),("CC0",r"CC0 1\.0"),("CC-BY",r"Creative Commons Attribution"),
                     ("GPL-family",r"GNU (?:Lesser |Affero )?General Public License")) if re.search(pattern,text,re.I)]
            legal.append({**meta,"text_markers":markers,"rights_verified":False})
        elif c["kind"]=="lock":
            locks.append((meta,text))
        else: raise ValueError("Unexpected control kind")
    lock_reports=[]
    for meta,text in locks:
        name=PurePosixPath(meta["path"]).name
        if name=="package-lock.json": rows,unresolved=npm_lock(text)
        elif name=="uv.lock": rows,unresolved=uv_lock(text)
        elif name=="pnpm-lock.yaml": rows,unresolved=pnpm_lock(text,direct_by_repo[meta["repo"]])
        else: raise ValueError("Unsupported lockfile")
        ids=Counter(r["purl"] for r in rows)
        for row in rows:
            key=row["purl"]
            item=components.setdefault(key,{k:row[k] for k in ("purl","ecosystem","name","version")}|{
                "declared_licenses":set(),"lock_occurrences":0,"with_integrity_declaration":0,"direct_name_match":False})
            if row["license_declared"]: item["declared_licenses"].add(row["license_declared"])
            item["lock_occurrences"]+=1
            item["direct_name_match"] |= row["direct_name_match"]
            item["with_integrity_declaration"]+=row["integrity_declared"]
        lock_reports.append({**meta,"package_occurrences":len(rows),"unique_components":len(ids),
                             "direct_name_matches":sum(r["direct_name_match"] for r in rows),
                             "other_or_transitive_occurrences":sum(not r["direct_name_match"] for r in rows),
                             "licenses_declared":sum(bool(r["license_declared"]) for r in rows),
                             "integrity_declarations":sum(r["integrity_declared"] for r in rows),
                             "unresolved_local_or_link_entries":unresolved,"components":sorted(ids)})
    for item in components.values():
        item["declared_licenses"]=sorted(item["declared_licenses"])
        item["license_review_required"]=True
        item["advisory_status"]="not-checked"
    return {"schema":1,"catalog_source":catalog["source"],"catalog_snapshot":catalog["snapshot_date"],
            "scope":"observed-lockfile-component-inventory-not-complete-closure",
            "controls_verified":len(observed),"legal_controls":legal,"manifests":manifests,"locks":lock_reports,
            "unique_components":len(components),"package_occurrences":sum(x["package_occurrences"] for x in lock_reports),
            "components_with_declared_license":sum(bool(v["declared_licenses"]) for v in components.values()),
            "components_without_declared_license":sum(not v["declared_licenses"] for v in components.values()),
            "components":sorted(components.values(),key=lambda x:x["purl"]),
            "advisory_coverage":False,"dependency_closure_verified":False,"file_rights_verified":False,
            "runtime_verified":False,"activation":False}


def osv_query(rows):
    payload={"queries":[{"package":{"name":x["name"],"ecosystem":{"npm":"npm","pypi":"PyPI"}[x["ecosystem"]]},
                         "version":x["version"]} for x in rows]}
    return json.dumps(payload,separators=(",",":")).encode()


def enrich(inventory, batches, registry):
    """Attach observations only to the exact component set and deterministic query batches."""
    rows=inventory["components"]
    chunks=[rows[i:i+75] for i in range(0,len(rows),75)]
    if len(batches)!=len(chunks):
        raise ValueError("Incomplete advisory batch list")
    advisory_evidence=[]
    for chunk,batch in zip(chunks,batches):
        expected=hashlib.sha256(osv_query(chunk)).hexdigest()
        if batch["queries_sha256"]!=expected:
            raise ValueError("Advisory query digest mismatch")
        entry={"queries_sha256":expected,"count":len(chunk)}
        if batch.get("error"):
            if batch["results"]: raise ValueError("Unexpected failed batch results")
            entry["status"]="unavailable"
        else:
            digest=batch.get("response_sha256","")
            if not re.fullmatch(r"[0-9a-f]{64}",digest) or len(batch["results"])!=len(chunk):
                raise ValueError("Incomplete advisory response")
            entry.update(status="observed",response_sha256=digest)
            for component,observed in zip(chunk,batch["results"]):
                ids=observed["ids"]
                if (component["purl"]!=observed["purl"] or not isinstance(ids,list)
                    or sorted(set(ids))!=ids or any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,120}",x) for x in ids)):
                    raise ValueError("Invalid advisory result identity")
                component["advisory_status"]="matches-require-review" if ids else "no-match-in-observed-response"
                component["advisory_ids"]=ids
        advisory_evidence.append(entry)
    candidates={c["purl"]:c for c in rows if c["direct_name_match"] and not c["declared_licenses"]}
    if {r["purl"] for r in registry}!=set(candidates) or len(registry)!=len(candidates):
        raise ValueError("Incomplete or duplicate registry results")
    for r in registry:
        c=candidates[r["purl"]]
        if r["status"]=="metadata-observed":
            if not re.fullmatch(r"[0-9a-f]{64}",r["sha256"] or ""):
                raise ValueError("Invalid registry response digest")
            if r["license"] is not None and not LICENSE.fullmatch(r["license"]):
                raise ValueError("Invalid registry license declaration")
        elif r["status"]!="unavailable" or r["sha256"] is not None or r["license"] is not None:
            raise ValueError("Invalid registry observation")
        c["registry_license_observation"]={k:r[k] for k in ("status","license","sha256")}
    for c in rows:
        labels=set(c["declared_licenses"])
        registry_license=c.get("registry_license_observation",{}).get("license")
        if registry_license: labels.add(registry_license)
        reasons=["rights-review-required"]
        substantive={x for x in labels if not re.search(r"(?i)^(?:SEE LICENSE|UNLICENSED|UNKNOWN|NOASSERTION|NONE)(?: |$)",x)}
        if not substantive: reasons.append("license-unknown")
        if labels-substantive: reasons.append("license-reference-or-placeholder-review")
        if any(re.search(r"(?i)(?:AGPL|LGPL|GPL|MPL|EUPL|SSPL)",x) for x in labels):
            reasons.append("reciprocal-license-review")
        if len(labels)>1: reasons.append("multiple-declarations-review")
        c["license_review_reasons"]=reasons
    inventory["advisory_evidence"]=advisory_evidence
    inventory["advisory_queries_observed"]=sum(c["advisory_status"]!="not-checked" for c in rows)
    inventory["advisory_components_with_matches"]=sum(c["advisory_status"]=="matches-require-review" for c in rows)
    inventory["distinct_advisory_ids"]=len({i for c in rows for i in c.get("advisory_ids",[])})
    inventory["advisory_coverage"]=inventory["advisory_queries_observed"]==len(rows)
    inventory["registry_targets"]=len(registry)
    inventory["registry_metadata_observed"]=sum(r["status"]=="metadata-observed" for r in registry)
    inventory["registry_license_declarations"]=sum(r["license"] is not None for r in registry)
    inventory["license_unknown_after_observations"]=sum("license-unknown" in c["license_review_reasons"] for c in rows)
    inventory["reciprocal_license_review_components"]=sum("reciprocal-license-review" in c["license_review_reasons"] for c in rows)
    return inventory


def cyclonedx(inventory):
    """Export component identities only; no complete dependency graph is claimed."""
    return {"bomFormat":"CycloneDX","specVersion":"1.5","version":1,
            "metadata":{"properties":[{"name":"gitmk:scope","value":inventory["scope"]}]},
            "components":[{"type":"library","bom-ref":r["purl"],"name":r["name"],
                           "version":r["version"],"purl":r["purl"]} for r in inventory["components"]],
            "compositions":[{"aggregate":"incomplete"}]}


def public_json(inventory):
    """Preserve decoded public package identities while avoiding address-shaped literals."""
    lines=[]
    items=list(inventory.items())
    for i,(key,value) in enumerate(items):
        if isinstance(value,list):
            serialized="[\n"+",\n".join("    "+json.dumps(x,separators=(",",":"),ensure_ascii=True) for x in value)+"\n  ]"
        else:
            serialized=json.dumps(value,separators=(",",":"),ensure_ascii=True)
        lines.append("  "+json.dumps(key)+": "+serialized+("," if i<len(items)-1 else ""))
    output="{\n"+"\n".join(lines)+"\n}\n"
    for component in inventory["components"]:
        purl=component["purl"]
        version=component["version"]
        escaped=purl.replace("@",r"\u0040")
        if re.fullmatch(r"[0-9]+(?:\.[0-9]+){3}",version):
            escaped=escaped.replace(version,version.replace(".",r"\u002e"))
            output=output.replace(json.dumps(version),'"'+version.replace(".",r"\u002e")+'"')
        output=output.replace(json.dumps(purl),'"'+escaped+'"')
    return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blobs",type=Path,required=True)
    parser.add_argument("--osv-observations",type=Path)
    parser.add_argument("--registry-observations",type=Path)
    parser.add_argument("--cyclonedx",action="store_true")
    args=parser.parse_args()
    refs=ROOT/"references"
    result=audit(_read(refs/"gitmk-skills.json"),_read(refs/"gitmk-companions-2026-12-27.json"),
                 _read(refs/"gitmk-tree-reconcile-2026-12-27.json"),args.blobs)
    if bool(args.osv_observations)!=bool(args.registry_observations):
        parser.error("Supply both observation files or neither")
    if args.osv_observations:
        result=enrich(result,_read(args.osv_observations.resolve()),_read(args.registry_observations.resolve()))
    if args.cyclonedx:
        print(json.dumps(cyclonedx(result),separators=(",",":"),ensure_ascii=True))
    else:
        print(public_json(result),end="")


if __name__=="__main__":
    main()
