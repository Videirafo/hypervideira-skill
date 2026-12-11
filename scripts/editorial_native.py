"""Explicit, revision-pinned Motion Pro native storyboard handoff."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from .editorial_bridge import read_json
from .editorial_render import build_args
from .editorial_review import revision

def check_checkout(repo, pin):
    repo = Path(repo).resolve(strict=True)
    if not isinstance(pin, str) or not re.fullmatch(r"[a-f0-9]{40}", pin):
        raise ValueError("exact native revision required")
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args], timeout=15)
    if git("rev-parse", "--show-toplevel").decode().strip() != str(repo):
        # Git on Windows may report forward slashes.
        if Path(git("rev-parse", "--show-toplevel").decode().strip()).resolve() != repo:
            raise ValueError("native repo root required")
    if git("rev-parse", "HEAD").decode().strip() != pin or git("status", "--porcelain").strip():
        raise ValueError("native checkout is dirty or revision differs")
    script = repo / "guided_plan.py"
    if not script.is_file() or script.is_symlink():
        raise ValueError("native planner missing")
    if git("ls-files", "--", "guided_plan.py").decode().strip() != "guided_plan.py":
        raise ValueError("native planner not tracked")
    return repo

def verify_report(report, duration):
    if not isinstance(report, dict) or report.get("schema") != "videira.guided-plan/1" or report.get("review_required") is not True or report.get("rendered") is not False:
        raise ValueError("invalid native plan")
    scenes = report.get("scenes")
    if not isinstance(scenes, list) or not 1 <= len(scenes) <= 6:
        raise ValueError("invalid scenes")
    for scene in scenes:
        if (not isinstance(scene,dict) or type(scene.get("seconds")) is not int
            or not 1 <= scene["seconds"] <= 24 or not isinstance(scene.get("title"),str)
            or not isinstance(scene.get("caption"),str)):
            raise ValueError("invalid scene")
    if sum(s["seconds"] for s in scenes) != duration:
        raise ValueError("native duration differs")
    guidance = report.get("guidance")
    if not isinstance(guidance,dict) or guidance.get("dispatch") is not False or guidance.get("rendered") is not False:
        raise ValueError("unsafe native guidance")
    return report

def prepare(job, native_repo, native_revision, skill_repo, duration=12, count=3):
    if type(duration) is not int or duration not in (8,12,18,24) or type(count) is not int or not 2 <= count <= 6:
        raise ValueError("unsupported native duration or scene count")
    build_args(job,duration,"font.ttf","preview.mp4")
    brief = job["content"]["brief"]
    if not isinstance(brief,str) or not 8 <= len(brief.strip()) <= 3000:
        raise ValueError("native brief out of range")
    repo = check_checkout(native_repo,native_revision)
    skill = Path(skill_repo).resolve(strict=True)
    data = subprocess.run([sys.executable,str(repo/"guided_plan.py"),"--skill-repo",str(skill),"--count",str(count),"--duration",str(duration)],cwd=repo,input=brief.encode("utf-8"),capture_output=True,check=True,timeout=45).stdout
    if len(data)>1024*1024:
        raise ValueError("native plan exceeds size limit")
    report=verify_report(json.loads(data),duration)
    return {"schema":1,"job_id":job["job_id"],"native_revision":native_revision,
            "native_engine":"motion-pro","native_plan":report,"plan_revision":revision(report),
            "publication":"not_authorized","rendered":False,"review_required":True}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("job");p.add_argument("output")
    p.add_argument("--native-repo",required=True)
    p.add_argument("--native-revision",required=True)
    p.add_argument("--skill-repo",required=True)
    p.add_argument("--duration",type=int,default=12);p.add_argument("--count",type=int,default=3)
    a=p.parse_args(argv)
    result=prepare(read_json(a.job),a.native_repo,a.native_revision,a.skill_repo,a.duration,a.count)
    with Path(a.output).open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2,ensure_ascii=True)
    print(json.dumps({"job_id":result["job_id"],"plan_revision":result["plan_revision"],"native_engine":result["native_engine"],"rendered":False}))
    return 0
