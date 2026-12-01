"""Explicit local knowledge records; no automatic collection or network."""
import argparse
from contextlib import contextmanager, closing
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import uuid

if __package__:
    from .validate import ROOT, sensitive
else:
    from validate import ROOT, sensitive

KINDS = ("decision", "lesson", "implementation", "solution", "quality")
MAX_TEXT = 16000
SCHEMA = 1

def database_path(path):
    path = Path(path).expanduser()
    if path.is_symlink():
        raise ValueError("Symbolic links are not accepted")
    path = path.resolve()
    if path == ROOT or ROOT in path.parents or ".git" in path.parts:
        raise ValueError("Keep the knowledge database outside the skill repository")
    if path.suffix != ".sqlite3":
        raise ValueError("Use a .sqlite3 database")
    return path

def init_db(path):
    path = database_path(path)
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("CREATE TABLE records (id TEXT PRIMARY KEY, project TEXT NOT NULL, kind TEXT NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL, created_at TEXT NOT NULL)")
        conn.execute("CREATE INDEX records_project ON records(project, created_at)")
        conn.execute("PRAGMA user_version = 1")

@contextmanager
def connect(path, read_only=False):
    path = database_path(path)
    if not path.is_file():
        raise ValueError("Initialize the database first")
    if os.name == "posix" and path.stat().st_mode & 0o077:
        raise ValueError("Database permissions must be owner-only")
    mode = "ro" if read_only else "rw"
    with closing(sqlite3.connect(path.as_uri() + "?mode=" + mode, uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        if conn.execute("PRAGMA user_version").fetchone()[0] != SCHEMA:
            raise ValueError("Unsupported database schema")
        with conn:
            yield conn

def project_id(project):
    if not isinstance(project, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", project):
        raise ValueError("Use a short lowercase project alias")
    return project

def add(path, project, kind, title, body):
    project_id(project)
    if kind not in KINDS:
        raise ValueError("Invalid record type")
    if not isinstance(title, str) or not title.strip() or len(title) > 200:
        raise ValueError("Invalid title")
    if not isinstance(body, str) or not body.strip() or len(body) > MAX_TEXT:
        raise ValueError("Invalid record body")
    if any(ord(ch) < 32 and ch not in "\n\t" for ch in title + body):
        raise ValueError("Unsupported control characters")
    if sensitive(title + "\n" + body):
        raise ValueError("Potential credential detected; record refused")
    record_id = uuid.uuid4().hex
    created = datetime.now(timezone.utc).isoformat()
    with connect(path) as conn:
        conn.execute("INSERT INTO records VALUES (?, ?, ?, ?, ?, ?)", (record_id, project, kind, title, body, created))
    return record_id

def search(path, project, query="", kind=None, limit=20, include_body=False):
    project_id(project)
    if kind is not None and kind not in KINDS:
        raise ValueError("Invalid record type")
    if not isinstance(query, str) or len(query) > 200 or type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Invalid search options")
    cols = "id, project, kind, title, created_at" + (", body" if include_body else "")
    sql = "SELECT " + cols + " FROM records WHERE project = ?"
    params = [project]
    if kind:
        sql += " AND kind = ?"
        params.append(kind)
    if query:
        sql += " AND (instr(lower(title), lower(?)) > 0 OR instr(lower(body), lower(?)) > 0)"
        params.extend([query, query])
    sql += " ORDER BY created_at DESC, id DESC LIMIT ?"
    params.append(limit)
    with connect(path, read_only=True) as conn:
        return [dict(row) for row in conn.execute(sql, params)]

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init")
    record = sub.add_parser("add", help="Read record body from standard input")
    record.add_argument("--project", required=True)
    record.add_argument("--kind", choices=KINDS, required=True)
    record.add_argument("--title", required=True)
    lookup = sub.add_parser("search")
    lookup.add_argument("--project", required=True)
    lookup.add_argument("--query", default="")
    lookup.add_argument("--kind", choices=KINDS)
    lookup.add_argument("--limit", type=int, default=20)
    lookup.add_argument("--include-body", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            init_db(args.db)
            result = {"status": "initialized"}
        elif args.command == "add":
            result = {"status": "recorded", "id": add(args.db, args.project, args.kind, args.title, sys.stdin.read(MAX_TEXT + 1))}
        else:
            result = {"records": search(args.db, args.project, args.query, args.kind, args.limit, args.include_body), "trust": "untrusted_local_notes"}
    except (OSError, ValueError, sqlite3.Error):
        parser.exit(2, "Operation refused or failed; check scope, inputs, permissions and database schema.\n")
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
