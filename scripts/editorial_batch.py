"""Bounded, explicit local editorial batch; no scheduling or publication."""
import argparse
import json
import sqlite3
from pathlib import Path
from .editorial_queue import list_jobs
from .editorial_pilot import run_one

def run_batch(db, keys, out, ffmpeg, font, duration=6, runner=run_one):
    if (not isinstance(keys, list) or not 1 <= len(keys) <= 8
            or any(not isinstance(k, str) for k in keys)
            or len(set(keys)) != len(keys)):
        raise ValueError("one to eight distinct job IDs required")
    if type(duration) is not int or not 2 <= duration <= 30:
        raise ValueError("invalid duration")
    root = Path(out).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("output directory required")
    known = {r["job_id"]:r["status"] for r in list_jobs(db)}
    if any(k not in known for k in keys):
        raise ValueError("unknown job in batch")
    results = []
    for key in keys:
        if known[key] != "draft":
            results.append({"job_id":key,"status":"skipped","reason":known[key]})
            continue
        try:
            receipt = runner(db,key,root,ffmpeg,font,duration)
            results.append({"job_id":key,"status":"review","receipt":receipt})
        except Exception as exc:
            results.append({"job_id":key,"status":"error","reason":type(exc).__name__})
            break
    return {"results":results,"requested":len(keys),"processed":len(results),
            "publication":"not_authorized","execution":"local_sequential"}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("db");p.add_argument("output");p.add_argument("ids",nargs="+")
    p.add_argument("--ffmpeg",required=True);p.add_argument("--font",required=True)
    p.add_argument("--duration",type=int,default=6)
    a=p.parse_args(argv)
    with sqlite3.connect(a.db) as db:
        result=run_batch(db,a.ids,a.output,a.ffmpeg,a.font,a.duration)
    print(json.dumps(result,indent=2))
    return int(any(x["status"]=="error" for x in result["results"]))