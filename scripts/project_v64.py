"""Private V64 project bundle; validates interchange, never dispatches or publishes."""
import argparse,json,math
from pathlib import Path
from .intelligence_lab_v16 import require,sha,write_json,check_file
from .intelligence_lab_v56 import capture_meta
from .intelligence_lab_v64 import validate_mouth
from .intelligence_lab_v32 import reference_receipt

FILES=("cinema-v64.mp4","dialogue.wav","captions.srt","mouth.json","face-channels.json","vmotion-native.json","motionstudio-timeline.json","quality.json")
def face_channels(source):
    data=capture_meta(source)
    names=sorted({k for r in data["frames"] for k in r["blendshapes"]})
    require(len(names)==52,"expected 52 source categories including neutral")
    return {"schema":"videira.face-channels/1","source_sha256":sha(source),"channels":names,"frames":[{"timestamp_ms":r["timestamp_ms"],"weights":{k:r["blendshapes"].get(k,0) for k in names},"observed":bool(r["blendshapes"])} for r in data["frames"]],"native_robot_mapping":"three_approximate_morphs","publication_authorized":False}
def references(items,approved=False):
    require(approved is True and 1<=len(items)<=8,"authorized reference set required")
    views=set();result=[]
    for view,path in items:
        require(view in ("front","left","right","back","three-quarter","top") and view not in views,"view must be unique")
        views.add(view);result.append(dict(reference_receipt(path,True),view=view))
    require(len({x["sha256"] for x in result})==len(result),"duplicate reference")
    return {"schema":"videira.reference-set/1","views":result,"reconstruction":"NOT_RUN","publication_authorized":False}
def bundle(root):
    root=Path(root).resolve(strict=True)
    files={}
    for name in FILES:
        p=root/name;require(p.is_file() and not p.is_symlink() and p.resolve().parent==root and p.stat().st_size<=128*1024*1024,"missing or invalid "+name)
        files[name]={"sha256":sha(p),"bytes":p.stat().st_size}
    q=json.loads((root/"quality.json").read_text(encoding="utf-8"));require(q["technical_pass"] is True and q["sha256"]==files["cinema-v64.mp4"]["sha256"] and q["media"]["width"]==1080 and q["media"]["height"]==1920 and q["media"]["frames"]==150,"technical gate")
    validate_mouth(root/"mouth.json")
    face=json.loads((root/"face-channels.json").read_text(encoding="utf-8"));require(len(face["channels"])==52,"face channels")
    vm=json.loads((root/"vmotion-native.json").read_text(encoding="utf-8"));ms=json.loads((root/"motionstudio-timeline.json").read_text(encoding="utf-8"))
    require(vm["schema"]=="vmotion-cinematic/1" and vm["motion"]["frames"]==150 and ms["frames"]==150,"native adapter contract")
    return {"schema":"videira.project-v64/1","fps":30,"frames":150,"actors":2,"files":files,"vmotion":"approximate_single_actor_gesture_and_rms","motionstudio":"mixed_audio_timeline","videira_mcp":"manual_remote_operation","publication_authorized":False,"dispatch":False}
def main():
    a=argparse.ArgumentParser();a.add_argument("command",choices=("face","bundle"));a.add_argument("--input",required=True);a.add_argument("--output",required=True);x=a.parse_args()
    write_json(x.output,face_channels(x.input) if x.command=="face" else bundle(x.input))
if __name__=="__main__":main()
