"""V72 validation gates; never infer rights, available GPU, or completed inference."""
import argparse,json,struct,shutil
from pathlib import Path
from .intelligence_lab_v16 import require,sha,write_json,check_file
from .project_v64 import references
def morph_inventory(path,source):
    f=check_file(path,128*1024*1024)
    with f.open("rb") as r:
        magic,version,total=struct.unpack("<4sII",r.read(12))
        require(magic==b"glTF" and version==2 and total==f.stat().st_size,"GLB header")
        n,t=struct.unpack("<I4s",r.read(8));require(t==b"JSON" and 0<n<=8*1024*1024,"GLB JSON")
        g=json.loads(r.read(n))
    names=set()
    for m in g.get("meshes",[]):
        targets=m.get("extras",{}).get("targetNames",[])
        require(isinstance(targets,list) and all(isinstance(x,str) for x in targets),"morph names")
        if targets and all(len(q.get("targets",[]))==len(targets) for q in m["primitives"]):names.update(targets)
    src=json.loads(Path(source).read_text(encoding="utf-8"))["channels"]
    require(len(src)==52 and len(set(src))==52,"source channels")
    expected=set(src)-{"_neutral"}
    return {"schema":"videira.morph-audit/1","asset_sha256":sha(f),"native_names":sorted(names),"matched":sorted(expected&names),"missing":sorted(expected-names),"neutral_is_baseline":True,"coverage_complete":expected<=names,"deformation_quality_reviewed":False}
def preflight():
    return {"schema":"videira.preflight-v72/1","executables":{k:bool(shutil.which(k)) for k in ("mfa","conda","micromamba","nvidia-smi","blender","ffmpeg","ffprobe")},"neural_reconstruction":"NOT_RUN","phoneme_alignment":"NOT_RUN","publication_authorized":False}
def main():
    p=argparse.ArgumentParser();p.add_argument("command",choices=["morphs","preflight"]);p.add_argument("--asset");p.add_argument("--source");p.add_argument("--output",required=True);a=p.parse_args()
    write_json(a.output,morph_inventory(a.asset,a.source) if a.command=="morphs" else preflight())
if __name__=="__main__":main()
