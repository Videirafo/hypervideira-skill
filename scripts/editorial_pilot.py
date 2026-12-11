"""Explicit one-job local pilot, with persistent status and render receipt."""
import argparse
import json
import sqlite3
from pathlib import Path
from .editorial_queue import list_jobs, transition
from .editorial_render import render
from .editorial_review import revision

def run_one(db, key, out, ffmpeg, font, duration=6, voice=None, renderer=render):
    rows = [r for r in list_jobs(db) if r["job_id"] == key]
    if len(rows) != 1 or rows[0]["status"] != "draft":
        raise ValueError("draft job required")
    job = rows[0]["job"]
    if revision(job["content"]) != key:
        raise ValueError("job integrity mismatch")
    root = Path(out).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("output directory required")
    target = root / (key + ".mp4")
    receipt = root / (key + ".json")
    if target.exists() or receipt.exists():
        raise ValueError("existing artifacts require review")
    if not transition(db,key,"draft","rendering"):
        raise ValueError("job already claimed")
    try:
        result = renderer(job,duration,ffmpeg,font,target,voice)
        if result.get("job_id") != key or result.get("status") != "decoded_preview":
            raise ValueError("invalid receipt")
        with receipt.open("x",encoding="utf-8") as f:
            json.dump(result,f,indent=2)
        if not transition(db,key,"rendering","review"):
            raise ValueError("job state changed")
        return result
    except Exception:
        transition(db,key,"rendering","failed")
        raise

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("db");p.add_argument("job_id");p.add_argument("output")
    p.add_argument("--ffmpeg",required=True);p.add_argument("--font",required=True)
    p.add_argument("--voice");p.add_argument("--duration",type=int,default=6)
    a=p.parse_args(argv)
    with sqlite3.connect(a.db) as db:
        print(json.dumps(run_one(db,a.job_id,a.output,a.ffmpeg,a.font,a.duration,a.voice),indent=2))
    return 0