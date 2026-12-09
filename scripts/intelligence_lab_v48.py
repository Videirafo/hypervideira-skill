"""V48 private 30-second licensed model showcase."""
import argparse, hashlib, json, struct, subprocess, shutil, math
from pathlib import Path
from .intelligence_lab_v16 import require, sha, write_json
from .media_quality import audit

MODEL_HASH="047f5e5fb3bb6d378bd1df16ca6137f2a596c99b3a1b5690b4020c05aaf6f319"
LINES=[("Idle","A criatividade começa com uma ideia."),("Walking","Cada passo abre novas possibilidades."),("Wave","Conectamos tecnologia e imaginação."),("Dance","Movimento dá vida às nossas histórias."),("Running","A evolução acontece a cada desafio."),("ThumbsUp","O futuro começa com o que criamos hoje.")]
def inspect_glb(path):
    require(sha(path)==MODEL_HASH,"unexpected model digest")
    with Path(path).open("rb") as f:
        magic,v,n=struct.unpack("<4sII",f.read(12))
        require(magic==b"glTF" and v==2 and n==Path(path).stat().st_size,"invalid GLB")
        length,kind=struct.unpack("<I4s",f.read(8));require(kind==b"JSON" and 0<length<8*1024*1024,"invalid GLB JSON")
        g=json.loads(f.read(length))
    require(g.get("skins") and g.get("animations"),"animated rig required")
    require(all(not x.get("uri") for x in g.get("buffers",[])+g.get("images",[])),"external resources not allowed")
    return {"sha256":MODEL_HASH,"license":"CC0-1.0","credit":"Tomás Laulhé (Quaternius); modifications Don McCurdy","source":"https://github.com/mrdoob/three.js/tree/r180/examples/models/gltf/RobotExpressive","animations":[x.get("name") for x in g["animations"]],"skins":len(g["skins"]),"morph_meshes":sum(any("targets" in q for q in m["primitives"]) for m in g["meshes"])}
def plan(asset):
    names=asset["animations"]
    require(all(a in names for a,_ in LINES),"missing animation")
    return {"schema":"videira.cinema-v48/1","width":1080,"height":1920,"fps":30,"frames":900,"asset":asset,"shots":[{"start":i*150,"end":(i+1)*150,"clip":a,"text":t,"shot":["wide","orbit","medium"][i%3],"color":["#0e7490","#6d28d9","#b45309"][i%3]} for i,(a,t) in enumerate(LINES)],"publication_authorized":False}
def validate_draft(draft,asset):
    base=plan(asset)
    require(isinstance(draft,dict) and all(draft.get(k)==base[k] for k in ("schema","width","height","fps","frames","asset","publication_authorized")),"draft header mismatch")
    shots=draft.get("shots")
    require(isinstance(shots,list) and len(shots)==6,"six shots required")
    import re
    for i,s in enumerate(shots):
        require(isinstance(s,dict) and set(s)=={"start","end","clip","text","shot","color"} and s["start"]==i*150 and s["end"]==(i+1)*150 and s["clip"] in asset["animations"] and s["shot"] in ("wide","orbit","medium") and isinstance(s["text"],str) and 1<=len(s["text"].strip())<=100 and not any(c in s["text"] for c in ("\n","\r")) and "-->" not in s["text"] and isinstance(s["color"],str) and re.fullmatch(r"#[0-9a-fA-F]{6}",s["color"]),"invalid shot")
    return dict(base,shots=shots)
def prepare(root,asset,model,bank,draft=None):
    import numpy as np
    import soundfile as sf
    from kokoro_onnx import Kokoro
    root=Path(root);require(not root.exists(),"new folder required");root.mkdir(parents=True)
    a=inspect_glb(asset);p=validate_draft(json.loads(Path(draft).read_text(encoding='utf-8-sig')),a) if draft else plan(a);write_json(root/"plan.json",p)
    k=Kokoro(str(model),str(bank));rate=24000
    t=np.arange(rate*30)/rate;mix=np.zeros((len(t),2),dtype=np.float32)
    music=sum(np.sin(2*np.pi*f*t)*.012 for f in (130.81,164.81,196.0));music*=np.minimum(1,t/.5)*np.minimum(1,(30-t)/.5)
    mix[:]=music[:,None];subs=[];report=[]
    def stamp(x):
        ms=round(x*1000);return f"00:{ms//60000:02}:{ms//1000%60:02},{ms%1000:03}"
    for i,s in enumerate(p["shots"]):
        a,r=k.create(s["text"],voice="pf_dora",speed=1.02,lang="pt-br");a=np.asarray(a,dtype=np.float32)
        require(r==rate and 0<len(a)<=rate*4.5 and np.isfinite(a).all(),"voice exceeds slot")
        start=rate*5*i+rate//4;end=start+len(a)
        mix[start:end]*=.35;mix[start:end]+=a[:,None]*.75
        sf.write(root/f"voice-{i}.wav",a,rate,subtype="PCM_16")
        subs.append(f"{i+1}\n{stamp(start/rate)} --> {stamp(end/rate)}\n{s['text']}\n")
        report.append({"scene":i,"duration":len(a)/rate,"sha256":sha(root/f"voice-{i}.wav")})
    peak=float(np.max(np.abs(mix)));require(peak>0,"empty mix")
    mix*=min(1,.8/peak);sf.write(root/"mix.wav",mix,rate,subtype="PCM_16")
    (root/"captions.srt").write_text("\n".join(subs),encoding="utf-8");write_json(root/"voice-report.json",report)
    print("VOICE_READY",len(report),flush=True)
def finish(root):
    root=Path(root);p=json.loads((root/"plan.json").read_text(encoding="utf-8"))
    r=json.loads((root/"frames/render-report.json").read_text(encoding="utf-8"))
    require(r["frames"]==900 and len(r["hashes"])==900 and r["asset_sha256"]==MODEL_HASH,"render mismatch")
    for i,h in enumerate(r["hashes"]):require(sha(root/"frames"/f"{i:06}.jpg")==h,"frame mismatch")
    out=root/"cinema-v48.mp4";ff=shutil.which("ffmpeg");require(ff,"FFmpeg required")
    subprocess.run([ff,"-nostdin","-v","error","-n","-framerate","30","-i",str(root/"frames/%06d.jpg"),"-i",str(root/"mix.wav"),"-i",str(root/"captions.srt"),"-map","0:v","-map","1:a","-map","2:s","-vf","scale=in_range=full:out_range=tv,format=yuv420p","-color_range","tv","-c:v","libx264","-preset","fast","-threads","2","-pix_fmt","yuv420p","-c:a","aac","-c:s","mov_text","-t","30","-movflags","+faststart",str(out)],check=True,timeout=300)
    q=audit(out,dict(width=1080,height=1920,fps=30,frames=900,audio=True,motion=True));write_json(root/"quality.json",q);require(q["technical_pass"],"QA failed")
    print(json.dumps(q),flush=True)
def main():
    a=argparse.ArgumentParser();a.add_argument("command",choices=["prepare","finish","inspect"]);a.add_argument("root");a.add_argument("--asset");a.add_argument("--model");a.add_argument("--bank");a.add_argument("--plan");x=a.parse_args()
    if x.command=="prepare":prepare(x.root,x.asset,x.model,x.bank,x.plan)
    elif x.command=="finish":finish(x.root)
    else:print(json.dumps(inspect_glb(x.root),ensure_ascii=True))
if __name__=="__main__":main()