"""Private SQLite studio project registry, explicit local execution and verified delivery."""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import time
import uuid
import zipfile
from .design_to_motion import require
from .character_profile import DEFAULT
from .studio_templates import compile_template,validate_story
from .studio_story import init_job,render_scene,finalize,verify_final,sha,load_job,verify_scene
from .hybrid_render import choose_worker

ID=re.compile(r"[a-f0-9]{32}")

def canonical(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

class Studio:
    def __init__(self,root):
        self.root=Path(root).resolve(strict=True)
        require(self.root.is_dir(),"private existing root required")
        self.db=sqlite3.connect(self.root/"projects.sqlite",timeout=10,isolation_level=None)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY,title TEXT NOT NULL,plan TEXT NOT NULL,
             digest TEXT NOT NULL,state TEXT NOT NULL,created INTEGER NOT NULL,updated INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,project TEXT NOT NULL,action TEXT NOT NULL,
             stamp INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS workers(id TEXT PRIMARY KEY,receipt TEXT NOT NULL);
        """)
    def close(self):self.db.close()
    @contextlib.contextmanager
    def tx(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:yield;self.db.execute("COMMIT")
        except BaseException:self.db.execute("ROLLBACK");raise
    def create(self,title,plan):
        require(isinstance(title,str) and 1<=len(title.strip())<=100 and all(ord(c)>=32 for c in title),"invalid title")
        validate_story(plan)
        key=uuid.uuid4().hex;now=int(time.time())
        with self.tx():
            self.db.execute("INSERT INTO projects VALUES(?,?,?,?,?,?,?)",(key,title.strip(),json.dumps(plan),canonical(plan),"draft",now,now))
            self.db.execute("INSERT INTO events(project,action,stamp) VALUES(?,?,?)",(key,"created",now))
        return key
    def import_project(self,title,source):
        require(isinstance(source,dict) and set(source)=={"schema","template","profile","lines"} and source["schema"]==1,"invalid editor project")
        return self.create(title,compile_template(source["template"],source["profile"],source["lines"]))
    def get(self,key):
        require(isinstance(key,str) and ID.fullmatch(key),"invalid project ID")
        r=self.db.execute("SELECT title,plan,digest,state,created,updated FROM projects WHERE id=?",(key,)).fetchone()
        require(r is not None,"project missing")
        title,raw,digest,state,created,updated=r
        p=json.loads(raw);validate_story(p);require(canonical(p)==digest,"project digest mismatch")
        return dict(id=key,title=title,plan=p,digest=digest,state=state,created=created,updated=updated)
    def list(self):
        return [self.get(r[0]) for r in self.db.execute("SELECT id FROM projects ORDER BY created,id")]
    def transition(self,key,old,new,action):
        with self.tx():
            require(self.db.execute("UPDATE projects SET state=?,updated=? WHERE id=? AND state=?",(new,int(time.time()),key,old)).rowcount==1,"state conflict")
            self.db.execute("INSERT INTO events(project,action,stamp) VALUES(?,?,?)",(key,action,int(time.time())))
    def folder(self,key):
        self.get(key);p=self.root/key
        require(not p.is_symlink(),"unsafe project folder");return p
    def initialize(self,key,model_plan,piper):
        project=self.get(key);require(project["state"]=="draft","project not draft")
        folder=self.folder(key);require(not folder.exists(),"partial job requires operator review")
        self.transition(key,"draft","initializing","initializing")
        try:r=init_job(folder,model_plan,project["plan"]["profile"],piper,project["plan"])
        except Exception:self.transition(key,"initializing","blocked","init_failed");raise
        self.transition(key,"initializing","ready","voice_generated")
        return r
    def check_job(self,key):
        project=self.get(key);root,p,r=load_job(self.folder(key))
        require(canonical(p)==project["digest"],"job plan differs from registry")
        return project,root,p,r
    def scene(self,key,package,index,sandbox_user=None):
        project,root,_,_=self.check_job(key)
        require(project["state"]=="ready","project not ready")
        return render_scene(root,package,index,sandbox_user)
    def finish(self,key,package):
        project,root,plan,voice=self.check_job(key)
        require(project["state"]=="ready","project not ready")
        package=Path(package).resolve(strict=True)
        for i in range(6):verify_scene(root,plan,voice,i,package)
        self.transition(key,"ready","assembling","assembling")
        try:r=finalize(root,package)
        except Exception:self.transition(key,"assembling","blocked","assembly_failed");raise
        self.transition(key,"assembling","review","technical_pass")
        return r
    def run(self,key,package,sandbox_user=None):
        project=self.get(key)
        if project["state"]=="review":return self.review(key,package)
        require(project["state"]=="ready","project not ready")
        for i in range(6):self.scene(key,package,i,sandbox_user)
        return self.finish(key,package)
    def review(self,key,package):
        project,root,_,_=self.check_job(key)
        require(project["state"]=="review","project not in review")
        return verify_final(root,package)
    def register_worker(self,receipt):
        require(isinstance(receipt,dict) and set(receipt)=={"id","approved","h264","cost_cents","free_bytes","ram_bytes","benchmark_fps"},"invalid worker receipt")
        choose_worker([receipt],540,960,60)
        with self.tx():self.db.execute("INSERT OR REPLACE INTO workers VALUES(?,?)",(receipt["id"],json.dumps(receipt)))
    def recommend_worker(self):
        receipts=[json.loads(x[0]) for x in self.db.execute("SELECT receipt FROM workers")]
        return {"worker":choose_worker(receipts,540,960,60),"dispatch":False,"evidence":"operator-supplied measurements"}
    def export(self,key,package,dest):
        r=self.review(key,package);folder=self.folder(key)/"final";dest=Path(dest).absolute()
        require(dest.suffix.lower()==".zip" and not dest.exists() and not dest.is_symlink() and dest.parent.is_dir(),"new ZIP required")
        names=("video.mp4","captions.srt","report.json")
        manifest={"schema":1,"project":key,"artifact_sha256":r["artifact_sha256"],"preview_only":True,"publication_authorized":False,"files":{n:sha(folder/n) for n in names}}
        with zipfile.ZipFile(dest,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
            for n in names:z.write(folder/n,n)
            z.writestr("manifest.json",json.dumps(manifest,indent=2))
        with zipfile.ZipFile(dest) as z:
            require(z.testzip() is None and all(hashlib.sha256(z.read(n)).hexdigest()==manifest["files"][n] for n in names),"delivery digest mismatch")
        return {"sha256":sha(dest),"bytes":dest.stat().st_size,"publication_authorized":False}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("root",type=Path)
    s=p.add_subparsers(dest="action",required=True)
    c=s.add_parser("create");c.add_argument("title");c.add_argument("kind");c.add_argument("lines",type=Path);c.add_argument("--profile",type=Path)
    c=s.add_parser("import");c.add_argument("title");c.add_argument("project",type=Path)
    s.add_parser("list")
    i=s.add_parser("init");i.add_argument("id");i.add_argument("model_plan",type=Path);i.add_argument("piper",type=Path)
    b=s.add_parser("scene");b.add_argument("id");b.add_argument("package",type=Path);b.add_argument("index",type=int);b.add_argument("--sandbox-user")
    run=s.add_parser("run");run.add_argument("id");run.add_argument("package",type=Path);run.add_argument("--sandbox-user")
    for action in ("finish","review","export"):
        x=s.add_parser(action);x.add_argument("id");x.add_argument("package",type=Path)
        if action=="export":x.add_argument("dest",type=Path)
    w=s.add_parser("register-worker");w.add_argument("receipt",type=Path)
    s.add_parser("recommend-worker")
    a=p.parse_args();studio=Studio(a.root)
    try:
        if a.action=="create":r={"id":studio.create(a.title,compile_template(a.kind,json.loads(a.profile.read_text()) if a.profile else DEFAULT,json.loads(a.lines.read_text())))}
        elif a.action=="import":
            require(a.project.stat().st_size<=16384,"editor project too large")
            r={"id":studio.import_project(a.title,json.loads(a.project.read_text(encoding="utf-8")))}
        elif a.action=="list":r=studio.list()
        elif a.action=="init":r=studio.initialize(a.id,a.model_plan,a.piper)
        elif a.action=="scene":r=studio.scene(a.id,a.package,a.index,a.sandbox_user)
        elif a.action=="run":r=studio.run(a.id,a.package,a.sandbox_user)
        elif a.action=="finish":r=studio.finish(a.id,a.package)
        elif a.action=="review":r=studio.review(a.id,a.package)
        elif a.action=="export":r=studio.export(a.id,a.package,a.dest)
        elif a.action=="register-worker":studio.register_worker(json.loads(a.receipt.read_text()));r={"registered":True,"dispatch":False}
        else:r=studio.recommend_worker()
        print(json.dumps(r,indent=2,ensure_ascii=False))
    finally:studio.close()
if __name__=="__main__":main()
