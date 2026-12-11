"""Persistent local editorial queue; no remote dispatch or publication."""
import json
import sqlite3
from datetime import datetime, timezone
from .editorial_review import revision

TRANSITIONS = {"draft": {"rendering"}, "rendering": {"draft", "review", "failed"},
               "failed": {"draft"}, "review": {"draft"}}

def connect(path):
    db = sqlite3.connect(path, timeout=10)
    db.execute("CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, payload TEXT NOT NULL, status TEXT NOT NULL, updated TEXT NOT NULL)")
    return db

def now():
    return datetime.now(timezone.utc).isoformat()

def enqueue(db, job):
    payload = job["content"]
    if payload.get("origin") == "retrospective_publication":
        raise ValueError("historical observations are not render jobs")
    key = revision(payload)
    if job.get("job_id") != key or job.get("dispatch") != "not_authorized" or job.get("cost_ceiling") != 0:
        raise ValueError("invalid job contract")
    with db:
        db.execute("INSERT OR IGNORE INTO jobs VALUES (?,?,?,?)",
                   (key, json.dumps(job, ensure_ascii=False), "draft", now()))
    return key

def transition(db, key, expected, target):
    if target not in TRANSITIONS.get(expected, set()):
        raise ValueError("invalid transition")
    with db:
        cursor = db.execute("UPDATE jobs SET status=?, updated=? WHERE id=? AND status=?",
                            (target, now(), key, expected))
        return cursor.rowcount == 1

def list_jobs(db):
    return [{"job_id": k, "job": json.loads(p), "status": s, "updated": u}
            for k,p,s,u in db.execute("SELECT id,payload,status,updated FROM jobs ORDER BY updated,id")]

def main(argv=None):
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("db", type=Path)
    parser.add_argument("operation", choices=("import","list","transition"))
    parser.add_argument("args", nargs="*")
    a = parser.parse_args(argv)
    with connect(a.db) as db:
        if a.operation == "import":
            if len(a.args) != 1:
                parser.error("provide plan JSON")
            with Path(a.args[0]).open("rb") as f:
                raw = f.read(1024*1024+1)
            if len(raw) > 1024*1024:
                parser.error("oversized plan")
            for job in json.loads(raw)["jobs"]:
                enqueue(db, job)
        elif a.operation == "transition":
            if len(a.args) != 3 or not transition(db, *a.args):
                parser.error("transition rejected")
        print(json.dumps({"jobs": list_jobs(db), "publication":"not_authorized"}, indent=2))
    return 0