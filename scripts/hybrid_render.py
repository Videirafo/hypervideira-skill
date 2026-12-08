"""Offline render job ledger, segment cache and resource-aware worker selection."""
import argparse
import contextlib
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import tempfile
import time
import uuid

from .design_to_motion import require, integer, compile_storyboard
from .design_render import preflight, raster_frame, render_mp4, verify_video

MAX_RAW=512*1024*1024
RESERVE=128*1024*1024
SHA=re.compile(r"[a-f0-9]{64}")
NAME=re.compile(r"[A-Za-z0-9_-]{1,64}")


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()


def file_digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def compile_job(source,revision):
    require(isinstance(revision,str) and SHA.fullmatch(revision),"renderer revision digest required")
    require(isinstance(source,dict) and set(source)<=
            {"version","fps","canvas","tokens","assets","states"},"solid-layer storyboard only")
    p=compile_storyboard(source)
    w,h,total=preflight(p)
    require(w%2==h%2==0 and w*h<=1920*1080 and 1<=p["fps"]<=60
            and 2<=total<=min(3600,p["fps"]*60),"job outside render limits")
    count=min(p["fps"]*2,1800,MAX_RAW//(w*h*3))
    require(count>=p["fps"],"one second exceeds segment budget")
    count=(count//p["fps"])*p["fps"]  # exact-second boundaries avoid concat timestamp rounding
    segments=[(start,min(total,start+count)) for start in range(0,total,count)]
    return p,segments,digest({"storyboard":source,"revision":revision,"schema":1})


def choose_worker(workers,w,h,count):
    require(isinstance(workers,list) and len(workers)<=32,"invalid worker list")
    raw=w*h*3*count
    eligible=[];seen=set()
    for worker in workers:
        require(isinstance(worker,dict) and isinstance(worker.get("id"),str)
                and NAME.fullmatch(worker["id"]) and worker["id"] not in seen,"invalid worker ID")
        seen.add(worker["id"])
        free=integer(worker.get("free_bytes"),0,2**60)
        ram=integer(worker.get("ram_bytes"),0,2**60)
        speed=worker.get("benchmark_fps")
        require(type(speed) in (int,float) and math.isfinite(speed) and 0<speed<=10000,"invalid benchmark")
        if (worker.get("approved") is True and worker.get("h264") is True
                and type(worker.get("cost_cents")) is int and worker["cost_cents"]==0
                and free>=raw+RESERVE and ram>=256*1024*1024):
            eligible.append((-speed,worker["id"]))
    return min(eligible)[1] if eligible else None


class Ledger:
    def __init__(self,path):
        self.db=sqlite3.connect(str(path),timeout=10,isolation_level=None)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA busy_timeout=10000")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, source TEXT NOT NULL, revision TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS segments(job TEXT NOT NULL,start INTEGER NOT NULL,end INTEGER NOT NULL,
            state TEXT NOT NULL DEFAULT 'queued',attempt INTEGER NOT NULL DEFAULT 0,
            worker TEXT,lease TEXT,expires INTEGER,sha TEXT,
            PRIMARY KEY(job,start),FOREIGN KEY(job) REFERENCES jobs(id));
        """)
    def close(self):
        self.db.close()
    @contextlib.contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
    def submit(self,source,revision):
        _,segments,job=compile_job(source,revision)
        with self.transaction():
            self.db.execute("INSERT OR IGNORE INTO jobs VALUES(?,?,?)",(job,json.dumps(source),revision))
            self.db.executemany("INSERT OR IGNORE INTO segments(job,start,end) VALUES(?,?,?)",
                               [(job,a,b) for a,b in segments])
        return job
    def claim(self,job,worker,ttl=900,now=None):
        require(isinstance(worker,str) and NAME.fullmatch(worker),"invalid worker")
        ttl=integer(ttl,30,3600)
        now=int(time.time()) if now is None else integer(now,0,2**62)
        with self.transaction():
            self.db.execute("UPDATE segments SET state=CASE WHEN attempt>=3 THEN 'failed' ELSE 'queued' END,worker=NULL,lease=NULL,expires=NULL WHERE job=? AND state='running' AND expires<=?",(job,now))
            row=self.db.execute("SELECT start,end FROM segments WHERE job=? AND state='queued' AND attempt<3 ORDER BY start LIMIT 1",(job,)).fetchone()
            if row is None:return None
            lease=uuid.uuid4().hex
            self.db.execute("UPDATE segments SET state='running',attempt=attempt+1,worker=?,lease=?,expires=? WHERE job=? AND start=?",(worker,lease,now+ttl,job,row[0]))
            return {"job":job,"start":row[0],"end":row[1],"lease":lease}
    def finish(self,claim,sha,now=None):
        require(isinstance(sha,str) and SHA.fullmatch(sha),"invalid artifact digest")
        now=int(time.time()) if now is None else integer(now,0,2**62)
        with self.transaction():
            changed=self.db.execute("UPDATE segments SET state='done',sha=?,worker=NULL,lease=NULL,expires=NULL WHERE job=? AND start=? AND lease=? AND state='running' AND expires>?",(sha,claim["job"],claim["start"],claim["lease"],now)).rowcount
            require(changed==1,"stale claim")
    def fail(self,claim):
        with self.transaction():
            self.db.execute("UPDATE segments SET state=CASE WHEN attempt>=3 THEN 'failed' ELSE 'queued' END,worker=NULL,lease=NULL,expires=NULL WHERE job=? AND start=? AND lease=? AND state='running'",(claim["job"],claim["start"],claim["lease"]))
    def source(self,job):
        row=self.db.execute("SELECT source,revision FROM jobs WHERE id=?",(job,)).fetchone()
        require(row is not None,"unknown job")
        return json.loads(row[0]),row[1]
    def status(self,job):
        return [dict(start=a,end=b,state=s,attempt=n,sha256=d) for a,b,s,n,d in
                self.db.execute("SELECT start,end,state,attempt,sha FROM segments WHERE job=? ORDER BY start",(job,))]
    def invalidate(self,job,start,sha):
        with self.transaction():
            self.db.execute("UPDATE segments SET state='queued',attempt=0,sha=NULL WHERE job=? AND start=? AND state='done' AND sha=?",(job,start,sha))


def cache_root(path,job):
    require(isinstance(job,str) and SHA.fullmatch(job),"invalid job ID")
    root=Path(path).resolve(strict=True)
    target=root/job
    require(root.is_dir() and not target.is_symlink(),"unsafe cache directory")
    target.mkdir(exist_ok=True)
    return target


def chunk_project(project,count):
    return {**project,"durationFrames":count}


def run_one(ledger,job,worker,cache,revision):
    source,expected=ledger.source(job)
    require(revision==expected,"renderer revision mismatch")
    project,_,actual=compile_job(source,revision)
    require(job==actual,"job digest mismatch")
    root=cache_root(cache,job)
    ffprobe=shutil.which("ffprobe")
    require(ffprobe and shutil.which("ffmpeg"),"local render tools missing")
    claim=ledger.claim(job,worker)
    if claim is None:return None
    start,end=claim["start"],claim["end"]
    try:
        with tempfile.TemporaryDirectory(dir=root) as folder:
            video=Path(folder)/"segment.mp4"
            render_mp4(chunk_project(project,end-start),video,
                       frame_renderer=lambda _,i:raster_frame(project,start+i))
            report=verify_video(video,chunk_project(project,end-start),ffprobe)
            target=root/(str(start)+"-"+report["sha256"]+".mp4")
            try:os.link(video,target)
            except FileExistsError:
                require(target.is_file() and not target.is_symlink(),"unsafe cache artifact")
                if file_digest(target)!=report["sha256"]:
                    # Replace only a corrupt engine-owned content-addressed entry.
                    os.replace(video,target)
            ledger.finish(claim,report["sha256"])
        return report
    except Exception:
        ledger.fail(claim)
        raise


def assemble(ledger,job,cache,output,revision):
    source,expected=ledger.source(job)
    require(expected==revision,"renderer revision mismatch")
    project,segments,actual=compile_job(source,revision)
    require(actual==job,"job digest mismatch")
    root=cache_root(cache,job)
    output=Path(output).absolute()
    require(output.suffix.lower()==".mp4" and output.parent.is_dir()
            and not output.exists() and not output.is_symlink(),"new MP4 required")
    rows=ledger.status(job)
    require(len(rows)==len(segments),"incomplete job ledger")
    ffmpeg,ffprobe=shutil.which("ffmpeg"),shutil.which("ffprobe")
    require(ffmpeg and ffprobe,"local tools missing")
    names=[]
    for row,(a,b) in zip(rows,segments):
        require((row["start"],row["end"])==(a,b) and row["state"]=="done"
                and isinstance(row["sha256"],str) and SHA.fullmatch(row["sha256"]),"job not complete")
        path=root/(str(a)+"-"+row["sha256"]+".mp4")
        try:
            require(path.is_file() and not path.is_symlink() and file_digest(path)==row["sha256"],"cache digest mismatch")
            verify_video(path,chunk_project(project,b-a),ffprobe)
        except (OSError,ValueError,subprocess.SubprocessError):
            ledger.invalidate(job,a,row["sha256"])
            raise
        names.append(path.name)
    with tempfile.TemporaryDirectory(dir=root) as folder:
        listing=Path(folder)/"concat.txt"
        # Hardlink only verified files into an isolated staging directory.
        for name in names:os.link(root/name,Path(folder)/name)
        listing.write_text("".join("file '"+name+"'\n" for name in names),encoding="ascii")
        staged=Path(folder)/"assembled.mp4"
        subprocess.run([ffmpeg,"-nostdin","-v","error","-f","concat","-safe","1",
                        "-i",str(listing),"-map","0:v:0","-c:v","copy","-movflags","+faststart",
                        str(staged)],check=True,capture_output=True,timeout=120)
        # Whole jobs may exceed legacy raw-disk limits. Verify final metadata directly.
        probe=json.loads(subprocess.check_output([ffprobe,"-v","error","-count_frames",
            "-select_streams","v:0","-show_entries","stream=codec_name,pix_fmt,width,height,avg_frame_rate,nb_read_frames",
            "-of","json",str(staged)],timeout=120))
        s=probe["streams"][0];n,d=map(int,s["avg_frame_rate"].split("/"))
        require(s["codec_name"]=="h264" and s["pix_fmt"]=="yuv420p"
                and s["width"]==project["canvas"]["width"] and s["height"]==project["canvas"]["height"]
                and int(s["nb_read_frames"])==project["durationFrames"] and d>0 and n==project["fps"]*d,"assembled metadata mismatch")
        subprocess.run([ffmpeg,"-nostdin","-v","error","-xerror","-i",str(staged),"-map","0:v:0","-f","null","-"],
                       check=True,capture_output=True,timeout=120)
        with tempfile.TemporaryDirectory(dir=output.parent) as dest:
            copy=Path(dest)/"final.mp4";shutil.copyfile(staged,copy)
            sha=file_digest(staged)
            require(file_digest(copy)==sha,"copy verification failed")
            os.link(copy,output)
    return {"job":job,"segments":len(rows),"sha256":sha,"frames":project["durationFrames"],
            "fps":project["fps"],"width":s["width"],"height":s["height"],"audio":False,
            "visual_reviewed":False,"remote_execution":False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db",type=Path,required=True)
    sub=parser.add_subparsers(dest="action",required=True)
    submit=sub.add_parser("submit");submit.add_argument("source",type=Path);submit.add_argument("revision")
    status=sub.add_parser("status");status.add_argument("job")
    work=sub.add_parser("work");work.add_argument("job");work.add_argument("worker");work.add_argument("cache",type=Path);work.add_argument("revision")
    merge=sub.add_parser("assemble");merge.add_argument("job");merge.add_argument("cache",type=Path);merge.add_argument("output",type=Path);merge.add_argument("revision")
    args=parser.parse_args()
    ledger=None
    try:
        ledger=Ledger(args.db)
        if args.action=="submit":
            require(args.source.stat().st_size<=8*1024*1024,"source too large")
            result={"job":ledger.submit(json.loads(args.source.read_text(encoding="utf-8")),args.revision)}
        elif args.action=="status":result=ledger.status(args.job)
        elif args.action=="work":result=run_one(ledger,args.job,args.worker,args.cache,args.revision)
        else:result=assemble(ledger,args.job,args.cache,args.output,args.revision)
        print(json.dumps(result,indent=2))
    except (ValueError,OSError,TypeError,KeyError,sqlite3.Error,subprocess.SubprocessError):
        parser.exit(2,"Hybrid render rejected\n")
    finally:
        if ledger:ledger.close()


if __name__=="__main__":
    main()
