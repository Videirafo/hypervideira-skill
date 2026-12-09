"""Import real MFA phone alignments from two independently aligned speakers."""
import argparse,json,wave,re,unicodedata
from pathlib import Path
from .intelligence_lab_v16 import require,sha,write_json,textgrid,alignment,viseme

def normalize_phone(phone):
    return unicodedata.normalize("NFC",re.sub(r"_(B|I|E|S)$","",phone.strip()))

def phone_class(phone):
    p=normalize_phone(phone)
    if p in ("","sil","sp","spn","<eps>"):return "closed"
    if p in ("ɟ","c","x","ɣ","h","ɦ","ç","ʂ","ʐ","ɕ","ʑ","ɹ","ɻ","ɫ","ɰ","ŋ","ɱ","ɳ","ʈ","ɖ"):return "E"
    result=viseme(p)
    if result=="closed" and "\u0303" in unicodedata.normalize("NFD",p):
        base="".join(c for c in unicodedata.normalize("NFD",p) if c!="\u0303")
        result=viseme(base)
    require(result!="closed","unmapped speech phone: "+p)
    return result

def map_phones(rows,audio,offset,duration):
    # Preserve exact acoustic intervals, only approximate visual classes.
    with wave.open(str(audio),"rb") as f: actual=f.getnframes()/f.getframerate()
    require(abs(actual-duration)<.02,"audio duration")
    cursor=0.;cues=[];n=0
    mapping={"closed":"X","M":"A","F":"G","A":"D","E":"C","O":"E","U":"F"}
    for row in rows:
        start,end,p=row["start"],row["end"],row["phone"]
        require(cursor<=start<end<=actual+.02,"invalid phone interval");cursor=end
        cls=phone_class(p)
        if cls!="closed":n+=1
        cues.append({"start":round(offset+start,6),"end":round(offset+end,6),"value":mapping[cls]})
    require(n>0 and any(c["value"] not in ("X","A") for c in cues),"no active visual speech")
    return cues,n

def import_actors(root,source,out,mouth=None):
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
        cues,n=map_phones(data["phones"],audio,line["start"],duration)
        # Frame classes are local to each actor's clean clip.
        frames=["closed"]*__import__("math").ceil(duration*30)
        for row in data["phones"]:
            for f in range(max(0,round(row["start"]*30)),min(len(frames),round(row["end"]*30))):frames[f]=phone_class(row["phone"])
        visemes=[]
        for f,v in enumerate(frames):
            if visemes and visemes[-1]["value"]==v:visemes[-1]["end"]=f+1
            else:visemes.append({"start":f,"end":f+1,"value":v})
        require(any(v["value"]!="closed" for v in visemes),"silent visual track")
        tracks.append({"actor":i,"voice":line["voice"],"start":line["start"],"end":line["end"],"phones":[dict(p,start=round(p["start"]+line["start"],6),end=round(p["end"]+line["start"],6)) for p in data["phones"]],"visemes":visemes,"cues":cues,"speech_phone_count":n,"audio_sha256":sha(audio),"textgrid_sha256":sha(grid),"transcript_sha256":sha(lab),"method":"mfa_phone_tier","review":"PENDING"})
    require(tracks[0]["end"]<=tracks[1]["start"],"unexpected overlap")
    write_json(out,{"schema":"videira.dialogue-phone-alignment/1","tracks":tracks,"fps":30,"publication_authorized":False})
    if mouth:write_json(mouth,[{"actor":t["actor"],"cues":t["cues"],"method":"mfa_phone_tier_approximate_visemes"} for t in tracks])
def main():
    p=argparse.ArgumentParser();p.add_argument("--aligned",required=True);p.add_argument("--source",required=True);p.add_argument("--output",required=True);p.add_argument("--mouth");a=p.parse_args()
    import_actors(a.aligned,a.source,a.output,a.mouth)
if __name__=="__main__":main()