"""Bridge local visual audio editor JSON to actual preview mixing."""
import argparse
import json
from pathlib import Path
import wave
from .creative_editing_v40 import import_audio_plan
from .creative_neural_v50 import sha
from .design_to_motion import require
from .sound_design import mix
def compile_editor(editor,assets,root,seconds=60):
    root=Path(root).resolve(strict=True)
    require(type(seconds) is int and 1<=seconds<=60,"invalid duration")
    p=import_audio_plan(editor,12);tracks=[]
    require(isinstance(assets,dict),"asset registry required")
    for t in p["tracks"]:
        name=t["name"];a=assets.get(name)
        require(isinstance(a,dict) and a.get("rights") in ("original","licensed"),"reviewed rights required")
        src=root/name
        require(src.is_file() and not src.is_symlink() and sha(src)==a.get("sha256"),"media digest mismatch")
        with wave.open(str(src),"rb") as f:
            require(f.getparams()[:3]==(1,2,48000),"mono PCM16 48kHz required")
            n=f.getnframes()
        require(t["start"]*4000+n<=seconds*48000,"clip exceeds timeline")
        require(abs(n/48000-(t["end"]-t["start"])/12)<=1/12,"duration mismatch")
        tracks.append(dict(role="ambience" if t["role"]=="sfx" else t["role"],path=name,start=t["start"],gain=t["gain"],rights_ok=True,language="pt-BR",listening_approved=False))
    return dict(fps=12,frames=seconds*12,tracks=tracks,events=[],channels=2)
def main():
    a=argparse.ArgumentParser();a.add_argument("editor",type=Path);a.add_argument("registry",type=Path);a.add_argument("root",type=Path);a.add_argument("output",type=Path);a.add_argument("--seconds",type=int,default=60);x=a.parse_args()
    p=compile_editor(json.loads(x.editor.read_text()),json.loads(x.registry.read_text()),x.root,x.seconds)
    print(json.dumps(mix(p,x.root,x.output,preview=True)))
if __name__=="__main__":main()
