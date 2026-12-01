"""Explicit review of local learning records. No automatic collection or execution."""
import argparse
import hashlib
import json
import re
import sqlite3
import sys
from pathlib import Path

if __package__:
    from .intelligence import add, connect, project_id
    from .privacy import inspect
    from .guardian import inspect_text
else:
    from intelligence import add, connect, project_id
    from privacy import inspect
    from guardian import inspect_text

KINDS = ("lesson", "solution", "decision")
PREFIX = "learning-review:"
MAX_REASON = 1000

def digest(record):
    payload = json.dumps([record[k] for k in
                          ("id", "project", "kind", "title", "body", "created_at")],
                         ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()

def get_record(conn, project, record_id):
    if not isinstance(record_id, str) or not re.fullmatch(r"[a-f0-9]{32}", record_id):
        raise ValueError("Invalid record identifier")
    record = conn.execute("SELECT * FROM records WHERE project = ? AND id = ?",
                          (project, record_id)).fetchone()
    if record is None or record["kind"] not in KINDS:
        raise ValueError("No candidate in the selected project")
    return dict(record)

def status(conn, record):
    latest = conn.execute(
        "SELECT body FROM records WHERE project = ? AND kind = 'quality' "
        "AND title = ? ORDER BY rowid DESC LIMIT 1",
        (record["project"], PREFIX + record["id"])).fetchone()
    if latest is None:
        return "pending"
    try:
        payload = json.loads(latest["body"])
        if not isinstance(payload, dict) or set(payload) != {"schema", "decision", "digest", "reason"}:
            return "invalid"
        if type(payload["schema"]) is not int or payload["schema"] != 1:
            return "invalid"
        if payload["decision"] not in ("approved", "rejected"):
            return "invalid"
        if not isinstance(payload["reason"], str) or not payload["reason"].strip():
            return "invalid"
        if payload["digest"] != digest(record):
            return "stale"
        return payload["decision"]
    except (ValueError, RecursionError, TypeError):
        return "invalid"

def safe_content(text):
    return not inspect(text) and not inspect_text(text, Path("note.md"))

def review(path, project, record_id, decision, reason):
    project_id(project)
    if decision not in ("approved", "rejected"):
        raise ValueError("Invalid review decision")
    if not isinstance(reason, str) or not reason.strip() or len(reason) > MAX_REASON or not safe_content(reason):
        raise ValueError("Use a short sanitized rationale")
    with connect(path, read_only=True) as conn:
        record = get_record(conn, project, record_id)
    if decision == "approved" and not safe_content(record["title"] + "\n" + record["body"]):
        raise ValueError("Candidate requires privacy or security review")
    body = json.dumps({"schema": 1, "decision": decision, "digest": digest(record), "reason": reason},
                      ensure_ascii=True)
    add(path, project, "quality", PREFIX + record_id, body)
    return {"status": decision, "id": record_id, "automatic_execution": False}

def candidates(path, project, limit=20):
    project_id(project)
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Invalid limit")
    with connect(path, read_only=True) as conn:
        conn.execute("BEGIN")
        rows = conn.execute(
            "SELECT * FROM records WHERE project = ? AND kind IN ('lesson','solution','decision') "
            "ORDER BY created_at DESC, id DESC LIMIT ?", (project, limit)).fetchall()
        return [{"id": r["id"], "kind": r["kind"], "status": status(conn, dict(r))}
                for r in rows]

def recall(path, project, record_id, include_body=False):
    project_id(project)
    with connect(path, read_only=True) as conn:
        conn.execute("BEGIN")
        record = get_record(conn, project, record_id)
        if status(conn, record) != "approved":
            raise ValueError("Candidate lacks a current approval")
        if not safe_content(record["title"] + "\n" + record["body"]):
            raise ValueError("Candidate failed current privacy or security checks")
        result = {"id": record["id"], "kind": record["kind"], "status": "approved",
                  "trust": "untrusted_local_notes", "automatic_execution": False}
        if include_body:
            result.update(title=record["title"], body=record["body"])
        return result

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--project", required=True)
    sub = parser.add_subparsers(dest="action", required=True)
    listing = sub.add_parser("candidates")
    listing.add_argument("--limit", type=int, default=20)
    reviewing = sub.add_parser("review")
    reviewing.add_argument("--id", required=True)
    reviewing.add_argument("--decision", choices=("approved", "rejected"), required=True)
    reuse = sub.add_parser("recall")
    reuse.add_argument("--id", required=True)
    reuse.add_argument("--include-body", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.action == "candidates":
            result = {"candidates": candidates(args.db, args.project, args.limit)}
        elif args.action == "review":
            result = review(args.db, args.project, args.id, args.decision, sys.stdin.read(MAX_REASON + 1))
        else:
            result = recall(args.db, args.project, args.id, args.include_body)
    except (OSError, ValueError, sqlite3.Error, RecursionError):
        parser.exit(2, "Operation refused; check scope, approval, privacy and database.\n")
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0
