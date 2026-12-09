"""Local Piper 1.9 neural speech with synthesis-time sample alignments."""
import argparse
import hashlib
import json
from pathlib import Path
import wave

MODELS={
    "cadu":("d5a662e3f606d5a49dd29ba9ce90c304ae45dd9543f8b0c773bcb0de282499de","28c27ae86debf5e304176c5be533bbb3a483e456f42272eeb7dbfede48dae741"),
    "faber":("75e913eb463db0b6ac7ddf68d3e4c9ac19ace36dc3b710a81039b448352b8ffc","6b6801319e5a70aa4d75c63343515f55d1cd671ecd1ac511586bc16216812261"),
}
REVISION="3aa81dc90fa03bbac332095ba85e1f705d495d13"
def sha(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def viseme(p):
    if p in ("m","b","p","_","^","$"):return "closed"
    if p in ("f","v"):return "F"
    if p in ("u","w","ʊ","o","ɔ"):return "O"
    if p in ("i","j","e","ɛ","ɪ"):return "E"
    if p in ("a","ɐ","ɑ","æ"):return "A"
    return "neutral"
def timeline(phonemes,rate):
    require(type(rate) is int and rate>0,"invalid rate")
    cursor=0;out=[]
    for a in phonemes:
        n=a["samples"];p=a["phoneme"]
        require(type(n) is int and n>=0 and isinstance(p,str),"invalid alignment")
        if n:out.append(dict(phoneme=p,viseme=viseme(p),start_sample=cursor,end_sample=cursor+n))
        cursor+=n
    return out,cursor
def synthesize(root,name,text,out):
    from piper_tts import PiperVoice
    require(name in MODELS and isinstance(text,str) and 0<len(text)<=500,"invalid voice request")
    root=Path(root).resolve(strict=True);out=Path(out).absolute()
    p=root/f"pt_BR-{name}-medium.onnx";c=Path(str(p)+".json")
    require(not p.is_symlink() and not c.is_symlink() and (sha(p),sha(c))==MODELS[name],"model integrity failure")
    require(not out.exists() and out.parent.is_dir(),"new WAV required")
    voice=PiperVoice.load(p,include_alignments=True)
    chunks=list(voice.synthesize(text,include_alignments=True))
    require(bool(chunks),"no audio")
    rate=int(chunks[0].sample_rate);raw=b"".join(x.audio_int16_bytes for x in chunks)
    require(all(x.sample_rate==rate for x in chunks) and len(raw)>0,"invalid audio")
    phonemes=[dict(phoneme=x.phoneme,samples=int(x.num_samples)) for chunk in chunks for x in (chunk.phoneme_alignments or [])]
    aligned,total=timeline(phonemes,rate)
    require(bool(aligned) and total==len(raw)//2,"alignment sample count mismatch")
    with out.open("xb") as h:
        with wave.open(h,"wb") as w:w.setparams((1,2,rate,0,"NONE","not compressed"));w.writeframes(raw)
    return dict(schema="piper-synthesis-alignment/1",voice=name,model_revision=REVISION,model_sha256=MODELS[name][0],audio_sha256=sha(out),rate=rate,samples=total,duration=total/rate,phonemes=aligned,alignment_source="Piper synthesis sample counts",forced_alignment=False,listening_approved=False,publication_authorized=False)
def main():
    a=argparse.ArgumentParser();a.add_argument("models",type=Path);a.add_argument("voice",choices=MODELS);a.add_argument("text");a.add_argument("output",type=Path);x=a.parse_args()
    r=synthesize(x.models,x.voice,x.text,x.output);x.output.with_suffix(".json").write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in r.items() if k!="phonemes"}),len(r["phonemes"]))
if __name__=="__main__":main()
