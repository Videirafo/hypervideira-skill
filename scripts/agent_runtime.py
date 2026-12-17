"""Bounded local agent job execution, durable receipts and review-only learning."""
import argparse
from contextlib import contextmanager, closing
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import time
import uuid

from .intelligence import database_path, project_id
from .learning import safe_content
from .route import route
from .catalog import build, search
from plugins.hypervideiraskill.tools.skill_selector import select

CAPABILITIES = ("route", "catalog-search", "skill-select", "repository-check", "creative-plan", "creative-proof", "creative-render", "temporal-matting", "depth-mesh", "kinetic-captions", "creative-review", "video-tracking", "viseme-preview", "facial-handoff", "facial-controls", "similarity-tracking")
MAX_ATTEMPTS = 3
LEASE_SECONDS = 60
TERMINAL = ("done", "failed", "cancelled")

def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False)

def digest(value):
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()

def valid_revision(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{40}", value):
        raise ValueError("Invalid revision")
    return value

def text_input(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 200 or not safe_content(value):
        raise ValueError("Invalid or unsafe input")
    return value.strip()

def init(path):
    path = database_path(path)
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("""CREATE TABLE jobs (
            id TEXT PRIMARY KEY, project TEXT NOT NULL, revision TEXT NOT NULL,
            capability TEXT NOT NULL, argument TEXT NOT NULL, state TEXT NOT NULL,
            attempts INTEGER NOT NULL DEFAULT 0, lease_until REAL, lease_id TEXT,
            worker TEXT, receipt TEXT, created REAL NOT NULL)""")
        db.execute("CREATE INDEX queue_scope ON jobs(project,revision,state,created,id)")
        db.execute("PRAGMA user_version=1")
        db.execute("PRAGMA application_id=1213612626")

@contextmanager
def connection(path):
    path = database_path(path)
    if not path.is_file() or (os.name == "posix" and path.stat().st_mode & 0o077):
        raise ValueError("Runtime database missing or not owner-only")
    with closing(sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=10)) as db:
        db.row_factory = sqlite3.Row
        if db.execute("PRAGMA application_id").fetchone()[0] != 1213612626 or db.execute("PRAGMA user_version").fetchone()[0] != 1:
            raise ValueError("Wrong runtime database")
        with db:
            yield db

def enqueue(path, project, revision, capability, argument):
    project_id(project)
    valid_revision(revision)
    if capability not in CAPABILITIES:
        raise ValueError("Capability not allowlisted")
    argument = text_input(argument)
    if capability == "repository-check" and argument != "public":
        raise ValueError("Repository check only supports public snapshot")
    if capability in ("creative-plan","creative-proof") and argument not in ("15","30"):
        raise ValueError("Creative qualification only supports 15 or 30 seconds")
    if capability == "creative-render":
        from .creative_production import format_spec
        format_spec(argument)
    if capability in ("temporal-matting","depth-mesh","kinetic-captions","creative-review","video-tracking","viseme-preview","facial-handoff","facial-controls","similarity-tracking") and argument!="synthetic":
        raise ValueError("Only synthetic qualification is enabled")
    key = digest([project, revision, capability, argument])
    with connection(path) as db:
        db.execute("INSERT OR IGNORE INTO jobs(id,project,revision,capability,argument,state,created) VALUES(?,?,?,?,?,'queued',?)",
                   (key, project, revision, capability, argument, time.time()))
        state = db.execute("SELECT state FROM jobs WHERE id=?", (key,)).fetchone()[0]
    return {"job_id": key, "state": state, "external_actions": False}

def claim(path, project, revision, worker, clock=time.time):
    project_id(project); valid_revision(revision); project_id(worker)
    now = clock()
    with connection(path) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("UPDATE jobs SET state='failed',lease_id=NULL,lease_until=NULL WHERE project=? AND revision=? AND state='running' AND lease_until<=? AND attempts>=?",
                   (project, revision, now, MAX_ATTEMPTS))
        row = db.execute("""SELECT * FROM jobs WHERE project=? AND revision=? AND attempts<?
            AND (state='queued' OR (state='running' AND lease_until<=?)) ORDER BY created,id LIMIT 1""",
            (project, revision, MAX_ATTEMPTS, now)).fetchone()
        if row is None:
            return None
        lease = uuid.uuid4().hex
        db.execute("UPDATE jobs SET state='running',attempts=attempts+1,lease_until=?,lease_id=?,worker=? WHERE id=?",
                   (now+(1200 if row["capability"] in ("creative-render","temporal-matting","kinetic-captions","video-tracking","viseme-preview","facial-handoff","facial-controls","similarity-tracking") else LEASE_SECONDS), lease, worker, row["id"]))
        return {"job_id": row["id"], "project": project, "revision": revision, "capability": row["capability"],
                "argument": row["argument"], "attempt": row["attempts"]+1, "lease_id": lease, "worker": worker}

def dispatch(capability, argument, media_directory=None, render_options=None):
    # Deliberately fixed dispatch; no shell, network, tool execution or arbitrary file paths.
    if capability in ("temporal-matting","depth-mesh","kinetic-captions","creative-review","video-tracking","viseme-preview","facial-handoff","facial-controls","similarity-tracking"):
        if argument!="synthetic" or media_directory is None:raise ValueError("Private synthetic directory required")
        if capability=="video-tracking":
            from .video_tracking import qualify
            if not render_options or not render_options.get("model_dir"):raise ValueError("Explicit local model directory required")
            return qualify(media_directory,render_options["model_dir"])
        if capability=="similarity-tracking":
            from .similarity_tracking import fixture
            return fixture()
        if capability=="facial-controls":
            from .facial_controls import qualify
        elif capability=="facial-handoff":
            from .facial_handoff import qualify
        elif capability=="viseme-preview":
            from .viseme_preview import qualify
        elif capability=="temporal-matting":
            from .temporal_vision import qualify
            if not render_options or not render_options.get("model_dir"):raise ValueError("Explicit local model directory required")
            return qualify(render_options["model_dir"],media_directory)
        elif capability=="depth-mesh":
            from .depth_geometry import qualify
        elif capability=="kinetic-captions":
            from .kinetic_captions import qualify
        else:
            from .creative_qualification import review as qualify
        return qualify(media_directory)
    if capability == "creative-render":
        from .creative_production import produce
        if media_directory is None or render_options is None:
            raise ValueError("Explicit operator render configuration required")
        return produce(argument,media_directory,**render_options)
    if capability == "route":
        return {"modules": route(argument)}
    if capability == "catalog-search":
        return {"matches": [entry["id"] for entry in search(build(), argument)][:10]}
    if capability == "skill-select":
        return select(query=argument)
    if capability in ("creative-plan","creative-proof") and argument in ("15","30"):
        from .creative_profiles import plan, verify_media
        if capability == "creative-plan":
            return plan(int(argument))
        if media_directory is None:
            raise ValueError("Operator must supply private media directory")
        return verify_media(int(argument),media_directory)
    if capability == "repository-check" and argument == "public":
        from .validate import ROOT, validate
        errors = validate(ROOT)
        return {"passed": not errors, "error_count": len(errors)}
    raise ValueError("Unsupported capability")

def complete(path, job, result, *, ok=True, clock=time.time):
    now = clock()
    with connection(path) as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT * FROM jobs WHERE id=? AND project=? AND revision=?",
                         (job["job_id"], job["project"], job["revision"])).fetchone()
        if row is None or row["state"] != "running" or row["lease_id"] != job["lease_id"] or row["lease_until"] <= now:
            raise ValueError("Lease expired or no longer owns job")
        payload = {"schema":1, "job_id":row["id"], "project":row["project"], "revision":row["revision"],
                   "capability":row["capability"], "attempt":row["attempts"], "worker":row["worker"],
                   "outcome":"pass" if ok else "fail", "result":result, "execution":"local_builtin",
                   "external_actions":False}
        body = canonical(payload)
        if len(body) > 16384 or not safe_content(body):
            raise ValueError("Unsafe receipt")
        receipt = {"payload": payload, "sha256": digest(payload)}
        state = "done" if ok else ("failed" if row["attempts"] >= MAX_ATTEMPTS else "queued")
        db.execute("UPDATE jobs SET state=?,receipt=?,lease_id=NULL,lease_until=NULL WHERE id=?",
                   (state, canonical(receipt), row["id"]))
    return {"state":state,"receipt":receipt}

def run_one(path, project, revision, worker, media_directory=None, render_options=None):
    job = claim(path, project, revision, worker)
    if job is None:
        return {"state":"idle"}
    try:
        result = dispatch(job["capability"], job["argument"], media_directory, render_options)
        ok = result.get("passed", True) is True
    except (OSError, ValueError, RuntimeError, sqlite3.Error, subprocess.SubprocessError, StopIteration, KeyError):
        result, ok = {"error":"local_operation_failed"}, False
    return complete(path, job, result, ok=ok)

def status(path, project, revision):
    project_id(project); valid_revision(revision)
    with connection(path) as db:
        rows = db.execute("SELECT id,capability,state,attempts FROM jobs WHERE project=? AND revision=? ORDER BY created,id LIMIT 100",
                          (project, revision)).fetchall()
        return {"jobs":[dict(row) for row in rows], "limit":100}

def cancel(path, project, revision, key):
    project_id(project); valid_revision(revision)
    with connection(path) as db:
        changed = db.execute("UPDATE jobs SET state='cancelled',lease_id=NULL,lease_until=NULL WHERE project=? AND revision=? AND id=? AND state IN ('queued','running')",
                             (project,revision,key)).rowcount
    return {"cancelled":bool(changed)}

def evidence(path, project, revision, key):
    project_id(project); valid_revision(revision)
    with connection(path) as db:
        row = db.execute("SELECT state,receipt FROM jobs WHERE id=? AND project=? AND revision=?",
                         (key,project,revision)).fetchone()
    if row is None or not row["receipt"]:
        raise ValueError("No receipt in scope")
    receipt = json.loads(row["receipt"])
    if receipt["sha256"] != digest(receipt["payload"]):
        raise ValueError("Receipt integrity mismatch")
    return {"state":row["state"],"receipt":receipt,"authenticity":"local_database_only"}

def learning_candidate(path, project, revision, key):
    observed = evidence(path,project,revision,key)
    payload = observed["receipt"]["payload"]
    if observed["state"] not in TERMINAL:
        raise ValueError("Wait for terminal state")
    return {"project":project,"revision":revision,"kind":"lesson","title":"Runtime evidence: "+payload["capability"],
            "body":"Observed "+payload["outcome"]+" on local capability "+payload["capability"]+
            "; receipt "+observed["receipt"]["sha256"]+". Review before reuse.",
            "status":"pending_review","automatically_promoted":False}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db",type=Path,required=True)
    sub = parser.add_subparsers(dest="action",required=True)
    sub.add_parser("init")
    for name in ("enqueue","run-one","status","cancel","evidence","learning-candidate"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--project",required=True)
        cmd.add_argument("--revision",required=True)
        if name == "enqueue":
            cmd.add_argument("--capability",choices=CAPABILITIES,required=True)
            cmd.add_argument("--argument",required=True)
        if name == "run-one":
            cmd.add_argument("--worker",required=True)
            cmd.add_argument("--media-directory",type=Path)
            cmd.add_argument("--piper",type=Path)
            cmd.add_argument("--voice-model",type=Path)
            cmd.add_argument("--font",type=Path)
            cmd.add_argument("--hyperframes",type=Path)
            cmd.add_argument("--gsap",type=Path)
            cmd.add_argument("--allow-fallback",action="store_true")
            cmd.add_argument("--model-dir",type=Path)
        if name in ("cancel","evidence","learning-candidate"):
            cmd.add_argument("--id",required=True)
    args=parser.parse_args(argv)
    try:
        if args.action=="init":
            init(args.db); result={"state":"initialized"}
        else:
            base=(args.db,args.project,args.revision)
            if args.action=="enqueue": result=enqueue(*base,args.capability,args.argument)
            elif args.action=="run-one":
                options={"piper":args.piper,"model":args.voice_model,"font":args.font,"hyperframes":args.hyperframes,"gsap":args.gsap,"allow_fallback":args.allow_fallback} if args.piper and args.voice_model else None
                if args.model_dir and options is None:options={"model_dir":args.model_dir}
                result=run_one(*base,args.worker,args.media_directory,options)
            elif args.action=="status": result=status(*base)
            elif args.action=="cancel": result=cancel(*base,args.id)
            elif args.action=="evidence": result=evidence(*base,args.id)
            else: result=learning_candidate(*base,args.id)
    except (ValueError,OSError,sqlite3.Error,KeyError):
        parser.exit(2,"Runtime operation refused or failed.\n")
    print(json.dumps(result,ensure_ascii=True,indent=2))
    return 0
