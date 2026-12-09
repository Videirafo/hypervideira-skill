"""Import real MFA phone alignments from two independently aligned speakers."""
import argparse,json,wave
from pathlib import Path
from .intelligence_lab_v16 import require,sha,write_json,textgrid,alignment

def import_actors(root,source,out):
    root=Path(root).resolve(strict=True);source=Path(source).resolve(strict=True)
    dialogue=json.loads((source/"dialogue.json").read_text(encoding="utf-8"))
    require(len(dialogue)==2,"two actors required")
    tracks=[]
    for i,line in enumerate(dialogue):
        audio=source/f"clean-{i}.wav";grid=root/f"actor-{i}.TextGrid"
        lab=root/f"actor-{i}.lab"
        require(lab.read_text(encoding="utf-8-sig").strip()==line["line"],"transcript mismatch")
        data=textgrid(grid,audio)
        with wave.open(str(audio),"rb") as f:duration=f.getnframes()/f.getframerate()
        require(abs(line["end"]-line["start"]-duration)<.02,"dialogue timing mismatch")
        require(any(p["phone"].strip() not in ("","sil","sp","spn","<eps>") for p in data["phones"]),"no speech phones")
        result=alignment(data,audio,30)
        tracks.append({"actor":i,"voice":line["voice"],"start":line["start"],"end":line["end"],"phones":[dict(p,start=round(p["start"]+line["start"],6),end=round(p["end"]+line["start"],6)) for p in data["phones"]],"visemes":result["visemes"],"audio_sha256":sha(audio),"textgrid_sha256":sha(grid),"transcript_sha256":sha(lab),"method":"mfa_phone_tier","review":"PENDING"})
    require(tracks[0]["end"]<=tracks[1]["start"],"unexpected overlap")
    write_json(out,{"schema":"videira.dialogue-phone-alignment/1","tracks":tracks,"fps":30,"publication_authorized":False})
def main():
    p=argparse.ArgumentParser();p.add_argument("--aligned",required=True);p.add_argument("--source",required=True);p.add_argument("--output",required=True);a=p.parse_args()
    import_actors(a.aligned,a.source,a.output)
if __name__=="__main__":main()
