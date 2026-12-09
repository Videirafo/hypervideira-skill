"""Intelligence Lab V11–V16, offline-first research extension. No remote dispatch."""
import argparse
import contextlib
import hashlib
import json
import math
import re
import shutil
import sqlite3
import subprocess
import tempfile
import time
import uuid
import wave
import zipfile
from pathlib import Path
from xml.etree import ElementTree
from .portable_rig import build_rig
from .character_engine import compile_plan, sample, DEFAULT_COLORS
from .hybrid_render import choose_worker

MAX_FILE=32*1024*1024
ROLES=("research","director","character","voice","motion","qa","compute")
def require(ok,msg):
    if not ok: raise ValueError(msg)
def sha(path):
    with Path(path).open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def digest(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def write_json(path,data):
    with Path(path).open("x",encoding="utf-8") as f: json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
def check_file(path,limit=MAX_FILE):
    p=Path(path)
    require(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=limit,"invalid local input")
    return p
def run(args,timeout=120):
    return subprocess.run(args,check=True,capture_output=True,timeout=timeout)
def tool(name):
    p=shutil.which(name)
    require(p is not None,"local tool missing: "+name)
    return p
def subtitle(text):
    def sec(x):
        h,m,s=x.replace(",",".").split(":")
        return int(h)*3600+int(m)*60+float(s)
    out=[]
    for block in re.split(r"\n\s*\n",text.strip()):
        lines=block.splitlines()
        for i,line in enumerate(lines):
            m=re.match(r"(\d+:\d\d:\d\d[,.]\d+)\s+-->\s+(\d+:\d\d:\d\d[,.]\d+)",line)
            if m:
                a,b=map(sec,m.groups()); body=" ".join(lines[i+1:]).strip()
                require(0<=a<b and body,"invalid subtitle")
                out.append({"start":a,"end":b,"text":body}); break
    require(out,"no subtitles found")
    return out
def probe_media(path):
    r=json.loads(run([tool("ffprobe"),"-v","error","-protocol_whitelist","file,pipe","-show_streams","-show_format","-of","json",str(path)]).stdout)
    duration=float(r["format"]["duration"]); require(math.isfinite(duration) and 0<duration<=3600,"media duration")
    return {"duration":duration,"streams":[{k:s[k] for k in ("codec_type","codec_name","width","height","r_frame_rate","sample_rate") if k in s} for s in r["streams"]]}
def extract(path,sidecar=None,model=None):
    p=check_file(path,512*1024*1024 if Path(path).suffix.lower() in (".mp4",".mov",".mkv",".wav",".mp3") else MAX_FILE)
    ext=p.suffix.lower()
    if ext in (".txt",".md"): return [{"text":p.read_text(encoding="utf-8-sig")}],"text"
    if ext==".srt": return subtitle(p.read_text(encoding="utf-8-sig")),"subtitle"
    if ext==".docx":
        with zipfile.ZipFile(p) as z:
            info=z.getinfo("word/document.xml"); require(info.file_size<=8*1024*1024,"DOCX XML limit")
            root=ElementTree.fromstring(z.read(info))
            ns="{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
            return [{"text":"".join(t.text or "" for t in par.iter(ns+"t"))} for par in root.iter(ns+"p")],"docx"
    if ext==".pdf":
        result=run([tool("pdftotext"),"-f","1","-l","100","-layout",str(p),"-"]).stdout.decode("utf-8",errors="replace")
        require(result.strip(),"PDF has no extractable text; OCR not performed")
        return [{"text":t,"page":i+1} for i,t in enumerate(result.split("\f")) if t.strip()],"pdf_first_100_pages"
    if ext in (".mp4",".mov",".mkv",".wav",".mp3"):
        metadata=probe_media(p)
        if sidecar:
            rows=subtitle(check_file(sidecar).read_text(encoding="utf-8-sig"))
            require(all(x["end"]<=metadata["duration"]+.25 for x in rows),"subtitle exceeds media")
            return rows,"media_supplied_subtitles"
        require(model and Path(model).is_dir(),"provide local Faster-Whisper model or SRT sidecar")
        from faster_whisper import WhisperModel
        m=WhisperModel(str(Path(model).resolve()),device="cpu",compute_type="int8",local_files_only=True,cpu_threads=2)
        with tempfile.TemporaryDirectory() as t:
            audio=Path(t)/"audio.wav"
            run([tool("ffmpeg"),"-nostdin","-v","error","-protocol_whitelist","file,pipe","-i",str(p),"-map","0:a:0","-ac","1","-ar","16000",str(audio)],180)
            segs,_=m.transcribe(str(audio),language="pt",beam_size=1,word_timestamps=True)
            rows=[{"start":s.start,"end":s.end,"text":s.text.strip(),"words":[{"start":w.start,"end":w.end,"word":w.word} for w in (s.words or [])]} for s in segs]
        return rows,"asr_local_unreviewed"
    raise ValueError("unsupported input")
class Knowledge:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS chunks(id TEXT PRIMARY KEY,project TEXT,source TEXT,location TEXT,body TEXT,status TEXT);
        CREATE TABLE IF NOT EXISTS memory(id TEXT PRIMARY KEY,project TEXT,role TEXT,kind TEXT,body TEXT,status TEXT);
        CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY,project TEXT,payload TEXT,state TEXT);
        """)
    def close(self): self.db.close()
    def __enter__(self):return self
    def __exit__(self,*args):self.close()
    def ingest(self,project,path,sidecar=None,model=None):
        rows,method=extract(path,sidecar,model)
        source=sha(path); ids=[]
        for i,row in enumerate(rows):
            body=row["text"].strip()
            for offset in range(0,len(body),1400):
                chunk=body[offset:offset+1600]
                location={k:v for k,v in row.items() if k!="text"}
                location.update(method=method,part=i,offset=offset,sidecar_sha256=sha(sidecar) if sidecar else None)
                ident=digest([project,source,location,chunk])
                self.db.execute("INSERT OR IGNORE INTO chunks VALUES(?,?,?,?,?,?)",(ident,project,source,json.dumps(location),chunk,"UNREVIEWED"));ids.append(ident)
        require(ids,"empty source");self.db.commit()
        return {"source_sha256":source,"method":method,"ids":ids}
    def remember(self,project,role,kind,body):
        require(role in ROLES and kind in ("reference","decision","observation","failure") and 0<len(body)<=12000,"invalid memory")
        ident=digest([project,role,kind,body])
        self.db.execute("INSERT OR IGNORE INTO memory VALUES(?,?,?,?,?,?)",(ident,project,role,kind,body,"UNREVIEWED"));self.db.commit()
        return ident
    def review(self,project,ident,table):
        require(table in ("chunks","memory"),"invalid table")
        require(self.db.execute("UPDATE "+table+" SET status='REVIEWED' WHERE project=? AND id=?",(project,ident)).rowcount==1,"record missing")
        self.db.commit()
    def search(self,project,q,semantic_model=None):
        rows=self.db.execute("SELECT id,body,source,location,status FROM chunks WHERE project=?",(project,)).fetchall()
        if semantic_model:
            # Only a preinstalled local model directory is accepted. No network download.
            require(Path(semantic_model).is_dir(),"local embedding model required")
            from fastembed import TextEmbedding
            m=TextEmbedding(model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",specific_model_path=str(Path(semantic_model).resolve()),local_files_only=True,threads=2)
            vs=list(m.embed([q]+[r[1] for r in rows]))
            def score(i,r):
                a,b=vs[0],vs[i+1];return float(a@b)/(float(math.sqrt(a@a)*math.sqrt(b@b)) or 1)
            mode="semantic_local"
        else:
            terms=set(re.findall(r"\w+",q.casefold()))
            def score(i,r):return len(terms&set(re.findall(r"\w+",r[1].casefold())))
            mode="lexical"
        hits=[{"id":r[0],"text":r[1],"source_sha256":r[2],"location":json.loads(r[3]),"status":r[4],"score":score(i,r)} for i,r in enumerate(rows)]
        return {"mode":mode,"hits":sorted((h for h in hits if h["score"]>0),key=lambda h:h["score"],reverse=True)[:5]}
    def plan(self,project,role,query):
        require(role in ROLES and 0<len(query)<=2000,"invalid task")
        memory=[{"id":i,"kind":k,"text":b} for i,k,b in self.db.execute("SELECT id,kind,body FROM memory WHERE project=? AND role=? AND status='REVIEWED' ORDER BY rowid DESC LIMIT 8",(project,role))]
        job={"schema":"videira.lab.task/1","id":uuid.uuid4().hex,"project":project,"role":role,"query":query,"references":self.search(project,query),"reviewed_memory":memory,"state":"PLANNED","budget_cents":0,"approval_required":True}
        self.db.execute("INSERT INTO tasks VALUES(?,?,?,?)",(job["id"],project,json.dumps(job),"PLANNED"));self.db.commit();return job
def character(profile):
    require(isinstance(profile,dict) and re.fullmatch(r"[a-zA-Z0-9_-]{1,48}",profile.get("id","")),"invalid ID")
    palette=profile.get("palette",{})
    require(set(palette)<=set(("skin","cloth","hair","boots")) and all(isinstance(v,str) and re.fullmatch(r"#[0-9a-fA-F]{6}",v) for v in palette.values()),"invalid palette")
    g=build_rig(profile.get("environment","studio"))
    for mat in g["materials"]:
        if mat["name"] in palette:
            c=palette[mat["name"]];mat["pbrMetallicRoughness"]["baseColorFactor"]=[int(c[i:i+2],16)/255 for i in (1,3,5)]+[1]
    g["extras"]={"character_id":profile["id"],"identity_sha256":digest(profile),"type":"customizable_rigid_primitive_rig","reference_likeness_verified":False}
    return g
# Approximate visual classes; time comes from an imported phone-tier alignment, not from text duration.
PHONE_GROUPS={"M":"p b m","F":"f v","A":"a ɐ ã","E":"e ɛ i ɪ ẽ ĩ j","O":"o ɔ õ","U":"u ʊ ũ w","closed":"sil sp spn <eps> "}
def viseme(phone):
    phone=re.sub(r"[ˈˌː0-9]","",phone.strip())
    if not phone:return "closed"
    for v,group in PHONE_GROUPS.items():
        if phone in group.split():return v
    return "E" if phone in ("s","z","ʃ","ʒ","t","d","n","l","ɲ","ʎ","ɾ","r","ʁ","k","g","ɡ","tʃ","dʒ") else "closed"
def alignment(data,audio,fps=30):
    require(data.get("schema")=="videira.phone-alignment/1" and data.get("audio_sha256")==sha(audio),"alignment not bound to audio")
    require(data.get("method") in ("mfa_phone_tier","manual_phone_timing","synthetic_fixture"),"unknown timing method")
    with wave.open(str(audio),"rb") as f: duration=f.getnframes()/f.getframerate()
    require(1<=fps<=60 and 0<duration<=60,"duration/fps")
    total=math.ceil(duration*fps); frames=["closed"]*total; cursor=0.
    for row in data["phones"]:
        a,b=row["start"],row["end"]; p=row["phone"]
        require(type(a) in (float,int) and type(b) in (float,int) and math.isfinite(a) and math.isfinite(b) and cursor<=a<b<=duration+.02 and isinstance(p,str) and len(p)<=32,"invalid phone timing")
        cursor=b
        for i in range(max(0,round(a*fps)),min(total,round(b*fps))):frames[i]=viseme(p)
    cues=[]
    for i,v in enumerate(frames):
        if cues and cues[-1]["value"]==v:cues[-1]["end"]=i+1
        else:cues.append({"start":i,"end":i+1,"value":v})
    return {"fps":fps,"frames":total,"visemes":cues,"audio_sha256":sha(audio),"method":data["method"],"review":"PENDING"}
def textgrid(path,audio):
    # Praat long-format TextGrid IntervalTier named phones; multi-speaker ambiguity rejected.
    text=check_file(path,4*1024*1024).read_text(encoding="utf-8-sig")
    tiers=re.split(r"(?m)^\s*item \[\d+\]:\s*$",text)[1:]
    matches=[t for t in tiers if re.search(r'(?m)^\s*name\s*=\s*"phones"\s*$',t,re.I)]
    require(len(matches)==1,"exactly one phones tier required")
    pattern=r'intervals \[\d+\]:\s*xmin\s*=\s*([\d.eE+-]+)\s*xmax\s*=\s*([\d.eE+-]+)\s*text\s*=\s*"([^"]*)"'
    rows=[{"start":float(a),"end":float(b),"phone":p} for a,b,p in re.findall(pattern,matches[0])]
    require(rows,"no intervals")
    return {"schema":"videira.phone-alignment/1","audio_sha256":sha(audio),"method":"mfa_phone_tier","phones":rows}
def forced_align(audio,transcript,dictionary,acoustic,fps=30):
    """Opt-in local MFA 3.x legacy model files, no model-download operation."""
    audio=check_file(audio); transcript=check_file(transcript,64*1024)
    dictionary=check_file(dictionary,64*1024*1024); acoustic=check_file(acoustic,512*1024*1024)
    require(audio.suffix.lower()==".wav" and transcript.suffix.lower() in (".txt",".lab"),"WAV and transcript required")
    with tempfile.TemporaryDirectory() as t:
        out=Path(t)/"aligned.TextGrid"
        run([tool("mfa"),"align_one",str(audio.resolve()),str(transcript.resolve()),str(dictionary.resolve()),str(acoustic.resolve()),str(out),"--output_format","long_textgrid","--num_jobs","1","--temporary_directory",str(Path(t)/"work")],180)
        result=alignment(textgrid(out,audio),audio,fps)
        result["provenance"]={"transcript_sha256":sha(transcript),"dictionary_sha256":sha(dictionary),"acoustic_sha256":sha(acoustic),"textgrid_sha256":sha(out)}
        return result
def render(audio,aligned,profile,output):
    from PIL import Image,ImageDraw
    require(aligned["audio_sha256"]==sha(audio),"audio mismatch")
    require(not Path(output).exists() and Path(output).suffix==".mp4","new MP4 required")
    fps=aligned["fps"]; n=aligned["frames"]; w,h=360,640
    colors=dict(DEFAULT_COLORS)
    for source,dest in (("skin","skin"),("hair","hair"),("cloth","shirt"),("boots","ink")):
        if source in profile.get("palette",{}):colors[dest]=profile["palette"][source]
    character(profile)
    plan=compile_plan({"fps":fps,"frames":n,"colors":colors,"poses":[{"start":0,"end":n,"value":"explain"}],"visemes":aligned["visemes"]})
    with tempfile.TemporaryDirectory() as t:
        tmp=Path(t);raw=tmp/"frames.rgb"
        require(w*h*3*n<=512*1024*1024,"render exceeds raw limit")
        with raw.open("wb") as f:
            for i in range(n):
                state=sample(plan,i); im=Image.new("RGB",(w,h),"#172337");d=ImageDraw.Draw(im)
                d.rounded_rectangle((14,16,346,624),radius=25,fill="#24354d")
                d.ellipse((100,505,260,532),fill="#101a2a")
                d.rounded_rectangle((133,270,227,423),radius=24,fill=colors["shirt"])
                for side,idx in ((-1,0),(1,2)):
                    x=180+side*43;y=287;a=math.radians(state["angles"][idx])
                    elbow=(x-side*math.sin(a)*65,y+math.cos(a)*65);hand=(elbow[0]+side*20,elbow[1]+48)
                    d.line([(x,y),elbow,hand],fill=colors["shirt"],width=26);d.ellipse((hand[0]-12,hand[1]-12,hand[0]+12,hand[1]+12),fill=colors["skin"])
                    d.line([(180+side*23,407),(180+side*26,510)],fill=colors["pants"],width=30)
                d.ellipse((126,151,234,271),fill=colors["skin"]);d.pieslice((123,140,237,258),180,360,fill=colors["hair"])
                for x in (162,198):d.ellipse((x-4,206,x+4,214),fill=colors["ink"])
                rx,ry=state["mouth"];d.ellipse((180-rx*1.6,239-ry,180+rx*1.6,239+ry),fill=colors["ink"])
                f.write(im.tobytes())
        temp=tmp/"out.mp4"
        run([tool("ffmpeg"),"-nostdin","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{w}x{h}","-r",str(fps),"-i",str(raw),"-i",str(audio),"-c:v","libx264","-threads","2","-pix_fmt","yuv420p","-c:a","aac","-shortest","-movflags","+faststart",str(temp)],120)
        run([tool("ffmpeg"),"-nostdin","-v","error","-i",str(temp),"-map","0:v:0","-map","0:a:0","-f","null","-"],120)
        meta=probe_media(temp)
        with Path(output).open("xb") as dst,temp.open("rb") as src:shutil.copyfileobj(src,dst)
    return {"sha256":sha(output),"metadata":meta,"decode":"PASS","alignment_method":aligned["method"],"artistic_review":"PENDING"}
def route(job,workers):
    require(job.get("purpose") in ("personal_research","local_production") and job.get("data_class") in ("synthetic","public_licensed","private"),"invalid policy")
    eligible=[]
    for w in workers:
        require(w.get("kind") in ("pc","s24","vps","kaggle"),"worker kind")
        if not w.get("online") or w.get("terminal_ready") is not True:continue
        if w["kind"]=="kaggle" and (job["purpose"]!="personal_research" or job["data_class"]=="private" or w.get("official_auth") is not True):continue
        if w["kind"]=="vps" and w.get("isolated_budget_ok") is not True:continue
        eligible.append(w)
    selected=choose_worker(eligible,job["width"],job["height"],job["segment_frames"])
    return {"selected":selected,"state":"AWAITING_MANUAL_APPROVAL" if selected else "BLOCKED","dispatch":False,"job_sha256":digest(job)}
def handoff(audio,aligned,profile,output,purpose="personal_research"):
    """Immutable manual transport package; no credentials or executable code."""
    require(purpose in ("personal_research","local_production"),"purpose")
    audio=check_file(audio); require(audio.suffix.lower()==".wav","WAV required")
    require(aligned.get("audio_sha256")==sha(audio),"audio mismatch")
    character(profile)
    items={"voice.wav":audio.read_bytes(),"alignment.json":json.dumps(aligned,allow_nan=False).encode(),"profile.json":json.dumps(profile,allow_nan=False).encode()}
    manifest={"schema":"videira.lab.handoff/1","purpose":purpose,"data_class":"private","budget_cents":0,"requires_manual_approval":True,"files":{n:hashlib.sha256(b).hexdigest() for n,b in items.items()}}
    with zipfile.ZipFile(output,"x",zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json",json.dumps(manifest,allow_nan=False))
        for n,b in items.items():z.writestr(n,b)
    return {"sha256":sha(output),"state":"READY_FOR_MANUAL_LOCAL_TRANSFER","dispatch":False}
def execute_handoff(package,output,approved=False):
    require(approved is True,"explicit manual approval required")
    with zipfile.ZipFile(check_file(package)) as z:
        infos=z.infolist()
        require(len(infos)==4 and {i.filename for i in infos}=={"manifest.json","voice.wav","alignment.json","profile.json"} and sum(i.file_size for i in infos)<=MAX_FILE+2*1024*1024,"invalid package")
        m=json.loads(z.read("manifest.json"))
        require(m.get("schema")=="videira.lab.handoff/1" and m.get("budget_cents")==0 and m.get("purpose") in ("personal_research","local_production") and m.get("data_class")=="private" and m.get("requires_manual_approval") is True,"package policy")
        require(set(m.get("files",{}))=={"voice.wav","alignment.json","profile.json"},"manifest files")
        data={n:z.read(n) for n in m["files"]}
        require(all(hashlib.sha256(b).hexdigest()==m["files"][n] for n,b in data.items()),"package digest mismatch")
        with tempfile.TemporaryDirectory() as t:
            audio=Path(t)/"voice.wav";audio.write_bytes(data["voice.wav"])
            result=render(audio,json.loads(data["alignment.json"]),json.loads(data["profile.json"]),output)
    return {"package_sha256":sha(package),"result":result}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("command",choices=["ingest","search","remember","review","plan","character","textgrid","align","force-align","render","route","pack","execute-pack"])
    p.add_argument("--db",default="lab-v16.sqlite");p.add_argument("--project",default="research");p.add_argument("--role",choices=ROLES,default="research");p.add_argument("--kind",default="reference");p.add_argument("--table",default="memory");p.add_argument("--input");p.add_argument("--sidecar");p.add_argument("--model");p.add_argument("--audio");p.add_argument("--profile");p.add_argument("--output");p.add_argument("--query");p.add_argument("--fps",type=int,default=30);p.add_argument("--dictionary");p.add_argument("--acoustic");p.add_argument("--approve",action="store_true")
    a=p.parse_args()
    def read(x):return json.loads(check_file(x).read_text(encoding="utf-8-sig"))
    if a.command in ("ingest","search","remember","review","plan"):
        with Knowledge(a.db) as k:
            fn={"ingest":lambda:k.ingest(a.project,a.input,a.sidecar,a.model),"search":lambda:k.search(a.project,a.query,a.model),"remember":lambda:k.remember(a.project,a.role,a.kind,a.query),"review":lambda:k.review(a.project,a.query,a.table),"plan":lambda:k.plan(a.project,a.role,a.query)}
            r=fn[a.command]()
    else:
        fn={"character":lambda:character(read(a.input)),"textgrid":lambda:textgrid(a.input,a.audio),"align":lambda:alignment(read(a.input),a.audio,a.fps),"force-align":lambda:forced_align(a.audio,a.input,a.dictionary,a.acoustic,a.fps) if a.approve else (_ for _ in ()).throw(ValueError("manual model approval required")),"pack":lambda:handoff(a.audio,read(a.input),read(a.profile),a.output),"execute-pack":lambda:execute_handoff(a.input,a.output,a.approve),"render":lambda:render(a.audio,read(a.input),read(a.profile),a.output),"route":lambda:route(read(a.input)["job"],read(a.input)["workers"])}
        r=fn[a.command]()
        if a.output and a.command not in ("render","pack","execute-pack"):write_json(a.output,r);r={"written":Path(a.output).name,"sha256":sha(a.output)}
    print(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False))
if __name__=="__main__":main()
