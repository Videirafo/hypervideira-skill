"""Portable, digest-bound, bounded V60 worker job. No scheduler or uploads."""
import argparse
import json
import platform
from pathlib import Path
from .creative_story_v60 import load, read, version, sample_visemes, SCENES
from .creative_neural_v60 import sha
from .webgl_preview_v70 import render_frames
from .design_to_motion import require
import hashlib

def package_digest(package):
    p=Path(package).resolve(strict=True)
    return hashlib.sha256((p/"build/three.module.js").read_bytes()+(p/"build/three.core.js").read_bytes()).hexdigest()
def manifest(root,package,index,offset=0):
    root,p=load(root)
    require(type(index) is int and 0<=index<6 and type(offset) is int and 0<=offset<=4,"invalid shot")
    voice=root/f"speech-{index}.wav";r=read(voice.with_suffix(".json"))
    require(r["audio_sha256"]==sha(voice),"voice integrity")
    _,_,env,shot=SCENES[index]
    return dict(schema="creative-worker-v60/1",engine=version(),package_sha256=package_digest(package),
        audio_sha256=sha(voice),environment=env,direction=dict(shot=shot,acting="explain"),
        start_frame=index*60+offset*12,visemes=sample_visemes(r,range(offset*12,offset*12+12)),
        width=1080,height=1920,fps=12,seconds=1,cost_ceiling_cents=0,publication_authorized=False)
def validate(job,package):
    require(isinstance(job,dict) and job.get("schema")=="creative-worker-v60/1","invalid manifest")
    require(job["engine"]==version() and job["package_sha256"]==package_digest(package),"worker revision/package mismatch")
    require((job["width"],job["height"],job["fps"],job["seconds"])==(1080,1920,12,1),"invalid budget")
    require(job["cost_ceiling_cents"]==0 and job["publication_authorized"] is False,"invalid permissions")
    require(type(job["start_frame"]) is int and 0<=job["start_frame"]<=348 and job["start_frame"]%12==0,"invalid frame")
    require(isinstance(job["audio_sha256"],str) and len(job["audio_sha256"])==64 and all(c in "0123456789abcdef" for c in job["audio_sha256"]),"invalid audio binding")
    require(isinstance(job["visemes"],list) and len(job["visemes"])==12 and all(v in ("closed","A","E","O","F","neutral") for v in job["visemes"]),"invalid visemes")
    index=job["start_frame"]//60
    _,_,env,shot=SCENES[index]
    require(job["environment"]==env and job["direction"]==dict(shot=shot,acting="explain"),"invalid scene")
def run(job,package,out,browser,user=None):
    validate(job,package);out=Path(out).absolute()
    r=render_frames(package,out,1080,1920,12,1,job["environment"],browser=browser,sandbox_user=user,
        start_frame=job["start_frame"],stage_variant="dual-v60",direction=job["direction"],visemes=job["visemes"])
    require(r["frames"]==12 and r["unique_frames"]==12 and r["webgl2"] and not r["sandbox_disabled"],"worker QA")
    for i,h in enumerate(r["frame_sha256"]):require(sha(out/f"{i:06d}.png")==h,"worker frame integrity")
    receipt=dict(schema="creative-worker-receipt/1",worker_os=platform.system(),job_sha256=hashlib.sha256(json.dumps(job,sort_keys=True,separators=(",",":")).encode()).hexdigest(),
        audio_sha256=job["audio_sha256"],renderer_sha256=sha(Path(__file__).with_name("webgl_preview_v70.py")),report=r,publication_authorized=False)
    (out/"receipt.json").write_text(json.dumps(receipt,indent=2),encoding="utf-8")
    return receipt
def main():
    a=argparse.ArgumentParser();s=a.add_subparsers(dest="action",required=True)
    x=s.add_parser("manifest");x.add_argument("root");x.add_argument("package");x.add_argument("index",type=int);x.add_argument("--offset",type=int,default=0)
    x=s.add_parser("run");x.add_argument("manifest",type=Path);x.add_argument("package");x.add_argument("output");x.add_argument("--browser",default="google-chrome");x.add_argument("--sandbox-user")
    z=a.parse_args()
    if z.action=="manifest":print(json.dumps(manifest(z.root,z.package,z.index,z.offset)))
    else:
        r=run(json.loads(z.manifest.read_text(encoding="utf-8-sig")),z.package,z.output,z.browser,z.sandbox_user)
        print(json.dumps(dict(worker_os=r["worker_os"],job_sha256=r["job_sha256"],frames=r["report"]["frames"],width=r["report"]["width"],height=r["report"]["height"],unique_frames=r["report"]["unique_frames"],webgl2=r["report"]["webgl2"],publication_authorized=False)))
if __name__=="__main__":main()