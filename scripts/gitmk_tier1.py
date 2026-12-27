"""Select and collect isolated GitMK Tier 1 pilot results without activation."""
from collections import Counter
import argparse
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path
import re

from .gitmk_preflight import git_blob
from .skill_static_audit import assess, _read, HARNESSES

ROOT = Path(__file__).resolve().parents[1]

def plan(catalog, batches, trees):
    known = {(r["repo"],r["path"]):r for r in catalog["skills"]}
    observed, licenses = {}, {}
    for batch in batches:
        if batch["catalog_source"] != catalog["source"] or batch["catalog_snapshot"] != catalog["snapshot_date"]:
            raise ValueError("Wrong snapshot")
        for row in batch["records"]:
            key=(row["repo"],row["path"])
            if key in observed or key not in known or row["blob"] != known[key]["blob"] or row["integrity_verified"] is not True:
                raise ValueError("Invalid observation")
            observed[key]=row
        for row in batch["licenses"]:
            if row["repo"] in licenses:
                raise ValueError("Duplicate license")
            licenses[row["repo"]]=row
    if set(known)!=set(observed):
        raise ValueError("Incomplete observations")
    indexes={}
    for repo in {r["repo"] for r in known.values()}:
        tree=trees[repo]
        if tree["truncated"] is not False or any(r["tree"]!=tree["sha"] for r in known.values() if r["repo"]==repo):
            raise ValueError("Incomplete or incorrect tree")
        entries={r["path"]:r for r in tree["tree"]}
        if len(entries)!=len(tree["tree"]):
            raise ValueError("Repeated tree path")
        indexes[repo]=entries
    records=[]
    for key,row in sorted(known.items()):
        repo,path=key
        entries=indexes[repo]
        source=entries[path]
        if source["sha"]!=row["blob"] or source["type"]!="blob" or source.get("size")!=row["bytes"]:
            raise ValueError("Tree entry mismatch")
        prefix=path.rsplit("/",1)[0]+"/"
        companions=[e for p,e in entries.items() if p.startswith(prefix) and p!=path and e["type"]!="tree"]
        nested=any(e["type"]=="blob" and "/" in p and prefix.startswith(p.rsplit("/",1)[0]+"/")
                   and re.fullmatch(r"(license|copying|notice)(\.[^/]+)?",p.rsplit("/",1)[-1],re.I)
                   for p,e in entries.items())
        prior=observed[key]
        license=licenses.get(repo,{})
        root=entries.get(license.get("path"),{})
        reasons=[]
        if companions: reasons.append("companion-files")
        if source["mode"]!="100644": reasons.append("nonregular-source")
        if nested: reasons.append("nested-license-review")
        if prior["signals"]: reasons.append("heuristic-signals")
        if row["name_collision"] or row["existing_name"]: reasons.append("name-conflict-review")
        if not license.get("root_text_matched") or license.get("tree")!=row["tree"] or root.get("sha")!=license.get("blob"):
            reasons.append("missing-root-license")
        records.append({"repo":repo,"path":path,"id":row["id"],"blob":row["blob"],
                        "sha256":prior["sha256"],"companion_files":len(companions),
                        "root_license_sha256":license.get("sha256"),"reasons":reasons})
    return records

def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _manifest(eligible, packages, destination=None):
    names={r["id"] for r in eligible}
    if len(names)!=len(eligible) or not names:
        raise ValueError("Empty or conflicting pilot names")
    if packages.resolve()!=packages or {p.name for p in packages.iterdir()}!=names:
        raise ValueError("Unexpected package set")
    manifest={}
    for item in eligible:
        name=item["id"]
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",name):
            raise ValueError("Unsafe name")
        folder=packages/name
        if folder.resolve()!=folder or not folder.is_dir() or {p.name for p in folder.iterdir()}!={"SKILL.md","LICENSE"}:
            raise ValueError("Unexpected package")
        if destination is not None:
            (destination/name).mkdir(mode=0o700)
        files={}
        for filename,expected in (("SKILL.md",item["sha256"]),("LICENSE",item["root_license_sha256"])):
            path=folder/filename
            if path.is_symlink() or not path.is_file():
                raise ValueError("Unsafe package file")
            data=path.read_bytes()
            digest=_digest(data)
            if expected!=digest or (filename=="SKILL.md" and git_blob(data)!=item["blob"]):
                raise ValueError("Package changed")
            files[filename]=digest
            if destination is not None:
                with (destination/name/filename).open("xb") as stream:
                    stream.write(data)
        manifest[name]=files
    return manifest


def run(plan_rows, packages, output, executable="skillevaluator", timeout=600):
    """Scan fresh verified copies then collect only the reports from that invocation."""
    eligible=[r for r in plan_rows if not r["reasons"]]
    packages=Path(packages).absolute()
    output=Path(output).absolute()
    if output.resolve()!=output or output.is_relative_to(ROOT) or output.is_relative_to(packages):
        raise ValueError("Use a fresh private output outside the checkout and packages")
    binary=shutil.which(executable)
    if binary is None:
        raise ValueError("SkillEvaluator executable not found")
    binary=Path(binary).absolute()
    output.mkdir(mode=0o700, exist_ok=False)
    staged=output/"packages"
    reports=output/"reports"
    home=output/"home"
    for directory in (staged, reports, home):
        directory.mkdir(mode=0o700)
    manifest=_manifest(eligible, packages, staged)
    manifest_bytes=json.dumps(manifest,sort_keys=True).encode()
    manifest_path=output/"package-manifest.json"
    with manifest_path.open("xb") as stream:
        stream.write(manifest_bytes)
    if _manifest(eligible,staged)!=manifest:
        raise ValueError("Staged package changed before evaluation")
    env={"HOME":str(home),"PATH":str(binary.parent)+os.pathsep+os.defpath,"LANG":"C.UTF-8"}
    with (output/"evaluation.log").open("xb") as stream:
        result=subprocess.run([str(binary),"validate",str(staged),"--tiers","1","--no-llm",
                               "--workers","2","--report","json","--output-dir",str(reports)],
                              cwd=output,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=timeout)
    if manifest_path.is_symlink() or manifest_path.read_bytes()!=manifest_bytes or _manifest(eligible,staged)!=manifest:
        raise ValueError("Package manifest changed during evaluation")
    return _collect(plan_rows,staged,reports,result.returncode,manifest)


def _collect(plan_rows, packages, reports, exit_code, manifest):
    eligible=[r for r in plan_rows if not r["reasons"]]
    names={r["id"] for r in eligible}
    if _manifest(eligible,packages)!=manifest:
        raise ValueError("Package changed before collection")
    summary=_read(reports/"catalog-summary.json")
    rows=summary["skills"]
    if len(rows)!=len(eligible) or {r["name"] for r in rows}!=names or summary["total"]!=len(eligible):
        raise ValueError("Incomplete pilot results")
    count=sum(r["passed"] is True for r in rows)
    if (any(type(r["passed"]) is not bool for r in rows) or summary["passed"]!=count or
            summary["failed"]!=len(rows)-count or summary["overall_passed"] is not (count==len(rows))):
        raise ValueError("Inconsistent verdict")
    results=[]
    for item in eligible:
        name=item["id"]
        folder=packages/name
        files=manifest[name]
        row=next(r for r in rows if r["name"]==name)
        filename=row.get("json_report","")
        if row.get("report_dir")!=name or row.get("report_scope")!="single_skill" or not re.fullmatch(r"skillevaluator-output-[a-zA-Z0-9-]+\.json",filename):
            raise ValueError("Wrong report scope")
        report_path=reports/name/filename
        report=_read(report_path)
        if report.get("version")!="1.5.0": raise ValueError("Unexpected evaluator version")
        if Path(report["target_path"])!=folder: raise ValueError("Report target mismatch")
        passed,harness=assess(name,report)
        static=passed and row["passed"] is True and set(harness)==HARNESSES
        results.append({"repo":item["repo"],"path":item["path"],"id":name,"blob":item["blob"],
                        "package_sha256":hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest(),
                        "report_sha256":hashlib.sha256(report_path.read_bytes()).hexdigest(),
                        "overall_status":report["overall_status"],"static_pass":static,
                        "incomplete_scans":report["incomplete_scans"],
                        "nonpassing_checks":[r["validator"] for r in report["results"] if r["status"]!="passed"],
                        "harness":harness,"file_rights_verified":False,"runtime_pass":False,"activation":False})
    if _manifest(eligible,packages)!=manifest:
        raise ValueError("Package changed during collection")
    passed=sum(r["static_pass"] for r in results)
    if exit_code!=0 and passed==len(results): raise ValueError("Evaluator exit contradicts results")
    return {"catalog_total":len(plan_rows),"with_companion_files":sum(r["companion_files"]>0 for r in plan_rows),
            "pilot_eligible":len(eligible),"not_evaluated":len(plan_rows)-len(eligible),
            "blocked_reasons":dict(sorted(Counter(s for r in plan_rows for s in r["reasons"]).items())),
            "evaluator_version":"1.5.0","exit_code":exit_code,"static_pass":passed,
            "evaluated":len(results),"run_manifest_sha256":_digest(json.dumps(manifest,sort_keys=True).encode()),"results":results,"activation":False,"runtime_verified":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--trees",type=Path,required=True)
    p.add_argument("--packages",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--executable",default="skillevaluator")
    a=p.parse_args()
    directory=ROOT/"references"
    rows=plan(_read(directory/"gitmk-skills.json"),[_read(directory/("gitmk-preflight-2026-12-"+d+".json")) for d in ("26","27")],_read(a.trees.resolve()))
    print(json.dumps(run(rows,a.packages,a.output,a.executable),indent=2))
if __name__=="__main__":
    main()
