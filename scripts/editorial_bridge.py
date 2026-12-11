"""Build reviewed local timeline handoffs and private editorial snapshots."""
import argparse
import hashlib
import html
import json
import re
import sqlite3
from pathlib import Path
from .editorial_plan import FORMATS, brand_errors, performance
from .editorial_review import revision
from .editorial_queue import list_jobs

def asset(root, record, kind):
    if not isinstance(record, dict):
        raise ValueError("invalid asset")
    name = record.get("path")
    frames = record.get("frames")
    if not isinstance(name, str) or not name or type(frames) is not int or not 1 <= frames <= 3600:
        raise ValueError("invalid asset metadata")
    rel = Path(name)
    root = Path(root).resolve(strict=True)
    p = root / rel
    suffixes = {".mp4", ".mov"} if kind == "video" else {".wav"}
    if (rel.is_absolute() or rel.drive or ".." in rel.parts or
            not p.resolve().is_relative_to(root) or
            any((root / Path(*rel.parts[:i])).is_symlink() for i in range(1, len(rel.parts)+1)) or
            not p.is_file() or p.suffix.lower() not in suffixes or
            not 0 < p.stat().st_size <= 512*1024*1024):
        raise ValueError("unsafe or missing asset")
    with p.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if digest != record.get("sha256"):
        raise ValueError("asset digest mismatch")
    return {"id":kind, "kind":kind, "path":rel.as_posix(), "durationFrames":frames,
            "sha256":digest}

def timeline(job, root, video, voice=None):
    c = job["content"]
    if job.get("job_id") != revision(c) or job.get("dispatch") != "not_authorized" or job.get("cost_ceiling") != 0:
        raise ValueError("invalid job")
    fmt = c.get("format")
    if not isinstance(fmt, str) or fmt not in FORMATS:
        raise ValueError("unsupported format")
    w,h,_ = FORMATS[fmt]
    if (c.get("width"),c.get("height")) != (w,h):
        raise ValueError("dimensions mismatch")
    v = asset(root,video,"video")
    total = v["durationFrames"]
    result = {"schema":1,"fps":30,"durationFrames":total,"width":w,"height":h,
              "assets":[v],"videoCuts":[{"asset":"video","start":0,"end":total,"sourceStart":0}],
              "dialogue":[]}
    if voice:
        a = asset(root,voice,"audio")
        if a["durationFrames"] > total:
            raise ValueError("voice exceeds timeline")
        result["assets"].append(a)
        result["dialogue"].append({"asset":"audio","start":0,"end":a["durationFrames"],
                                   "sourceStart":0,"speaker":"narrator"})
    return {"timeline":result,"job_id":job["job_id"],"revision":revision(result),
            "renderer_hint":job.get("renderer_hint"),"publication":"not_authorized",
            "frame_metadata":"supplied_not_measured","native_validation":"pending"}

def profiles(db):
    db.execute("CREATE TABLE IF NOT EXISTS brands (id TEXT, revision TEXT, payload TEXT, PRIMARY KEY(id,revision))")
    return db

def save_brand(db, key, profile):
    if not isinstance(key,str) or not re.fullmatch(r"[a-z0-9_-]{1,64}",key) or brand_errors(profile):
        raise ValueError("invalid brand")
    rev = revision(profile)
    with db:
        db.execute("INSERT OR IGNORE INTO brands VALUES (?,?,?)",
                   (key,rev,json.dumps(profile,ensure_ascii=False)))
    return rev

def read_brands(db):
    return [{"id":k,"revision":r,"profile":json.loads(p)}
            for k,r,p in db.execute("SELECT id,revision,payload FROM brands ORDER BY id,revision")]

def dashboard(jobs, brands):
    esc = lambda v: html.escape(str(v))
    rows = "".join("<tr><td>"+esc(j["job"]["content"]["brief"])+"</td><td>"+
                   esc(j["job"]["content"]["format"])+"</td><td>"+esc(j["status"])+"</td></tr>"
                   for j in jobs)
    names = "".join("<li>"+esc(b["profile"]["name"])+" - "+esc(b["revision"][:12])+"</li>" for b in brands)
    return ("<!doctype html><html lang='pt-BR'><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width, initial-scale=1'>"
            "<title>Editorial Studio</title><style>body{font:16px system-ui;background:#14202b;color:#fff;"
            "max-width:960px;margin:auto;padding:24px}table{width:100%;border-collapse:collapse}"
            "td,th{padding:12px;border-bottom:1px solid #697785;text-align:left;overflow-wrap:anywhere}"
            "h1{color:#e3b77d}section{overflow:auto}</style><h1>Editorial Studio</h1>"
            "<p>Snapshot local. Publicacao nao autorizada.</p><h2>Marcas</h2><ul>"+names+
            "</ul><h2>Fila</h2><section><table><tr><th>Pauta</th><th>Formato</th><th>Estado</th></tr>"+
            rows+"</table></section></html>")

def read_json(path):
    with Path(path).open("rb") as f:
        data = f.read(1024*1024+1)
    if len(data)>1024*1024:
        raise ValueError("oversize input")
    return json.loads(data)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    a=sub.add_parser("timeline");a.add_argument("job");a.add_argument("root");a.add_argument("assets")
    a=sub.add_parser("brand-add");a.add_argument("db");a.add_argument("key");a.add_argument("profile")
    a=sub.add_parser("dashboard");a.add_argument("queue");a.add_argument("brands");a.add_argument("output")
    a=p.parse_args(argv)
    if a.action=="timeline":
        assets=read_json(a.assets)
        print(json.dumps(timeline(read_json(a.job),a.root,assets["video"],assets.get("voice")),indent=2))
    elif a.action=="brand-add":
        with sqlite3.connect(a.db) as db:
            print(save_brand(profiles(db),a.key,read_json(a.profile)))
    else:
        with sqlite3.connect(a.queue) as q, sqlite3.connect(a.brands) as b:
            with Path(a.output).open("x",encoding="utf-8") as f:
                f.write(dashboard(list_jobs(q),read_brands(profiles(b))))
        print("SNAPSHOT_CREATED")
    return 0