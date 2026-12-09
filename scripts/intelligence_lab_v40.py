"""V40: original full-HD benchmark, private manual reference profile and delivery contract."""
import argparse,json,shutil,subprocess
from pathlib import Path
from .intelligence_lab_v32 import build_plan,reference_receipt
from .intelligence_lab_v24 import mouth_track,agent_draft
from .intelligence_lab_v16 import require,sha,write_json
from .media_quality import audit

def plan(profile=None,reference=None):
    old=build_plan(profile,reference)
    scene=dict(old["scenes"][0],end=90)
    return dict(schema="videira.cinema-hd/1",fps=30,width=1080,height=1920,frames=90,profile=old["profile"],identity_sha256=old["identity_sha256"],reference=reference,scenes=[scene],publication_authorized=False)
def prepare(source,root):
    source=Path(source).resolve(strict=True);root=Path(root).absolute()
    require(not root.exists(),"new private folder required")
    old=json.loads((source/"plan.json").read_text(encoding="utf-8"))
    p=plan(old["profile"]);root.mkdir(parents=True)
    write_json(root/"plan.json",p)
    voice=source/"voice-0.wav"
    import wave
    with wave.open(str(voice),"rb") as f:duration=f.getnframes()/f.getframerate()
    cues=json.loads((source/"cues-0.json").read_text(encoding="utf-8"))["mouthCues"]
    track=[[0,0,0] for _ in range(90)]
    for f in mouth_track(cues,duration,30)["frames"]:
        idx=8+f["frame"]
        require(idx<90,"voice exceeds sample")
        track[idx]=f["morphs"]
    write_json(root/"face-track.json",track)
    ff=shutil.which("ffmpeg");require(ff,"FFmpeg required")
    subprocess.run([ff,"-nostdin","-v","error","-n","-i",str(source/"mix.wav"),"-t","3","-c:a","pcm_s16le",str(root/"mix.wav")],check=True,timeout=30)
    (root/"captions.srt").write_text("1\n00:00:00,250 --> 00:00:02,455\n"+old["scenes"][0]["text"]+"\n",encoding="utf-8")
    return p
def finish(root):
    root=Path(root).resolve(strict=True);p=json.loads((root/"plan.json").read_text(encoding="utf-8"));require(p==plan(p["profile"],p.get("reference")),"plan mismatch")
    r=json.loads((root/"frames/render-report.json").read_text(encoding="utf-8"))
    require(r["frames"]==90 and r["fps"]==30 and r["width"]==1080 and r["height"]==1920 and r["identity_sha256"]==p["identity_sha256"] and len(r["frame_sha256"])==90,"frame contract mismatch")
    for i,h in enumerate(r["frame_sha256"]):require(sha(root/"frames"/f"{i:06d}.png")==h,"frame digest mismatch")
    ff=shutil.which("ffmpeg");require(ff,"FFmpeg required");out=root/"cinema-v40.mp4"
    subprocess.run([ff,"-nostdin","-v","error","-n","-framerate","30","-i",str(root/"frames/%06d.png"),"-i",str(root/"mix.wav"),"-i",str(root/"captions.srt"),"-map","0:v:0","-map","1:a:0","-map","2:s:0","-c:v","libx264","-preset","fast","-threads","2","-pix_fmt","yuv420p","-c:a","aac","-c:s","mov_text","-metadata:s:s:0","language=por","-t","3","-movflags","+faststart",str(out)],check=True,timeout=120)
    q=audit(out,dict(width=1080,height=1920,fps=30,frames=90,audio=True,motion=True));write_json(root/"quality.json",q);require(q["technical_pass"],"QA failed")
    manifest={"schema":"videira.cinema-delivery/1","fps":30,"width":1080,"height":1920,"frames":90,"identity_sha256":p["identity_sha256"],"files":{n:sha(root/n) for n in ("cinema-v40.mp4","mix.wav","captions.srt","plan.json","quality.json")},"publication_authorized":False}
    write_json(root/"delivery.json",manifest);return q
def main():
    a=argparse.ArgumentParser();a.add_argument("command",choices=["prepare","finish"]);a.add_argument("root");a.add_argument("--source");x=a.parse_args()
    print(json.dumps(prepare(x.source,x.root) if x.command=="prepare" else finish(x.root),ensure_ascii=True))
if __name__=="__main__":main()
