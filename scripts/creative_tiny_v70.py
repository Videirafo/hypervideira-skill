"""Pinned offline Tiny-Voca PT-BR research adapter; separate from Piper."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import wave

REVISION="596401fc87f1635f73326872001e370d3aedab9b"
FILES={
 "model/tiny-voca-ptbr.onnx":"f6819ce8cd6eebf5cee2f5a9911c017fe348373fcb1dd42fe56ef885561eecde",
 "model/tiny-voca-ptbr.json":"1e495cbe1726f79dff37c2d9808d95d6251da1f10f26091d73f53cf78a68832b",
 "tiny_voca_ptbr/__init__.py":"8de2a2ede98f7d03a2d4cc8241f9c67060ea65b7734f15079a0a2c4b57177495",
 "tiny_voca_ptbr/normalize_ptbr.py":"f32246fca583a19dddb48bebbeabdce674213f90d2b3d9cf58fee78719680d25",
 "tiny_voca_ptbr/text.py":"b554ecf3d86f06d6782e10267607bb77e57455e056f9598943cfa5480b1019db",
 "tiny_voca_ptbr/voice.py":"173ad0f271730747f898cff943565d8ea341f92b4042b9d08e882c9e317224ed",
 "LICENSE":"cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30",
 "NOTICE":"12bbcca6d90412485509b4c199e430872777ea8d0c2b9ea0356905ab8a42e929",
}
PRESETS={"neutral":(1.,0.,1.),"energetic":(1.08,.6,1.15),"calm":(.92,-.4,.85),"reflective":(.88,-.6,.9)}
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def verify(root):
    root=Path(root).resolve(strict=True)
    require(not (root/"tiny_voca_ptbr").is_symlink() and not (root/"model").is_symlink(),"symlink rejected")
    for name,digest in FILES.items():
        p=root/name;require(p.is_file() and not p.is_symlink() and sha(p)==digest,"pinned file mismatch: "+name)
    require({p.name for p in (root/"tiny_voca_ptbr").glob("*.py")}=={"__init__.py","normalize_ptbr.py","text.py","voice.py"},"unexpected source")
    require(not any((root/"tiny_voca_ptbr").rglob("*.pyc")),"cached source rejected")
    return root
def synthesize(root,voice,text,preset,out):
    root=verify(root);require(voice in ("F","M") and preset in PRESETS,"unknown voice or prosody")
    require(isinstance(text,str) and 0<len(text.strip())<=500,"bounded text required")
    out=Path(out).absolute();require(out.parent.is_dir() and not out.exists(),"new WAV required")
    require(not any(k=="tiny_voca_ptbr" or k.startswith("tiny_voca_ptbr.") for k in sys.modules),"fresh isolated interpreter required")
    # Only the verified external source is loaded, and no weights or source are redistributed.
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(root))
    try:
        import numpy as np
        from tiny_voca_ptbr import Voice
        model=Voice(threads=1)
        speed,shift,melody=PRESETS[preset]
        samples,phones=model.speak(text,voice,speed,shift,melody)
        require(len(samples)>0 and np.isfinite(samples).all() and float(np.max(np.abs(samples)))<=1,"invalid samples")
        with out.open("xb") as f:
            with wave.open(f,"wb") as w:
                w.setparams((1,2,int(model.sample_rate),0,"NONE","not compressed"))
                w.writeframes((samples*32767).astype("<i2").tobytes())
        return dict(schema="creative-tiny-v70/1",model_revision=REVISION,voice=voice,preset=preset,speed=speed,semitones=shift,pitch_range=melody,
                    sample_rate=int(model.sample_rate),samples=len(samples),duration=len(samples)/model.sample_rate,peak=float(np.max(np.abs(samples))),
                    unknown=[x for p in phones for x in p.unknown],sha256=sha(out),phonemes_aligned=False,listening_approved=False,publication_authorized=False)
    finally:sys.path.pop(0)
def main():
    a=argparse.ArgumentParser();a.add_argument("root");a.add_argument("voice",choices=["F","M"]);a.add_argument("text");a.add_argument("output");a.add_argument("--preset",choices=PRESETS,default="neutral");x=a.parse_args()
    r=synthesize(x.root,x.voice,x.text,x.preset,x.output);print(json.dumps(r,ensure_ascii=False))
if __name__=="__main__":main()
