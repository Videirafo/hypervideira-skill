"""Deterministic performance controls from reviewed visemes and authored direction."""
import math
import json
import tempfile
from pathlib import Path
from .creative_production import private_root, sha

POSES={"X":(0.,0.,0.),"A":(0.,0.,0.),"B":(.18,0.,0.),"C":(.55,0.,.22),"D":(1.,0.,0.),"E":(.55,.75,0.),"G":(.14,0.,.08)}
MOODS={"neutral":(0.,0.),"happy":(.45,.2),"thoughtful":(.05,-.1),"surprised":(.1,.55)}

def compile_controls(track, direction):
    if track.get("schema")!="videira-estimated-visemes/1" or track.get("neural_lipsync") is not False or track.get("review_required") is not True or track.get("publication_authorized") is not False or track.get("fps")!=30:
        raise ValueError("Estimated preview only")
    n=track.get("frames")
    if type(n) is not int or not 1<=n<=900:raise ValueError("Invalid frames")
    import re
    if not re.fullmatch(r"[a-f0-9]{64}",track.get("audio_sha256","")):raise ValueError("Invalid audio hash")
    codes=[]
    for cue in track["visemes"]:
        a,b=cue["start"],cue["end"]
        if type(a) is not int or type(b) is not int or a!=len(codes) or not a<b<=n or cue["value"] not in POSES:raise ValueError("Invalid viseme coverage")
        codes.extend([cue["value"]]*(b-a))
    if len(codes)!=n:raise ValueError("Incomplete track")
    if not isinstance(direction,list) or not 1<=len(direction)<=20:raise ValueError("Invalid authored direction")
    mood=[]
    for cue in direction:
        a,b=cue["start"],cue["end"]
        if type(a) is not int or type(b) is not int or a!=len(mood) or not a<b<=n or cue["mood"] not in MOODS:raise ValueError("Invalid mood coverage")
        mood.extend([cue["mood"]]*(b-a))
    if len(mood)!=n:raise ValueError("Incomplete direction")
    result=[];old=[0.,0.,0.,0.,0.,0.,0.]
    for f,code in enumerate(codes):
        jaw,rounding,smile=POSES[code];ms,brow=MOODS[mood[f]]
        # Authored acting direction, not emotional inference.
        target=[jaw,rounding,max(smile,ms),brow,.12*math.sin(f/65),.05*math.sin(f/49),.06*math.sin(f/83)]
        # Preserve closures rather than smoothing through a closed mouth.
        values=[v+max(-.25,min(.25,t-v)) for v,t in zip(old,target)]
        if code in ("A","X"):values[0]=0.;values[1]=0.
        old=values
        blink=max(0.,1-abs((f%101)-93)/3)
        result.append({"frame":f,"code":code,"mood":mood[f],"jaw":round(values[0],5),"round":round(values[1],5),"smile":round(values[2],5),"brow":round(values[3],5),"gaze_x":round(values[4],5),"gaze_y":round(values[5],5),"head_yaw":round(values[6],5),"blink":round(blink,5)})
    return {"schema":"videira-facial-controls/1","fps":30,"frames":n,"audio_sha256":track["audio_sha256"],"method":"estimated_visemes_authored_acting","neural_lipsync":False,"review_required":True,"publication_authorized":False,"controls":result}

def qualify(root):
    root=private_root(root)
    track=json.loads((root/"facial-handoff-vfaup68g"/"visemes.json").read_text())
    voice=root.parent/"production-v10"/"production-c8mha1bc"/"voice.wav"
    if sha(voice)!=track["audio_sha256"]:raise ValueError("Audio mismatch")
    data=compile_controls(track,[{"start":0,"end":150,"mood":"thoughtful"},{"start":150,"end":300,"mood":"neutral"},{"start":300,"end":450,"mood":"happy"}])
    work=Path(tempfile.mkdtemp(prefix="facial-controls-",dir=root));file=work/"controls.json";file.write_text(json.dumps(data,separators=(",",":")))
    result={"passed":True,"frames":len(data["controls"]),"moods":len({x["mood"] for x in data["controls"]}),"blinks":sum(x["blink"]==1 for x in data["controls"]),"controls_sha256":sha(file),"audio_sha256":data["audio_sha256"],"artifact":work.name,"neural_lipsync":False,"human_review_required":True}
    (work/"receipt.json").write_text(json.dumps(result,indent=2));return result
