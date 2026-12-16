"""Validated, audio-bound facial handoff for the existing VMotion rig."""
import json
import math
from pathlib import Path
import tempfile
import wave
from .creative_production import private_root, sha

MAP={"rest":"X","closed":"A","round":"E","wide":"C","open":"D","teeth":"G","neutral":"B"}

def compile_track(states,audio_sha256,duration):
    import re
    if not isinstance(audio_sha256,str) or not re.fullmatch(r"[a-f0-9]{64}",audio_sha256):
        raise ValueError("Invalid audio digest")
    if type(duration) not in (int,float) or not math.isfinite(duration) or not 0<duration<=30:
        raise ValueError("Invalid duration")
    if not isinstance(states,list) or len(states)!=math.ceil(duration*30):
        raise ValueError("Incomplete frame sequence")
    cues=[]
    for index,state in enumerate(states):
        if not isinstance(state,dict) or type(state.get("frame")) is not int or state["frame"]!=index or state.get("viseme") not in MAP:
            raise ValueError("Invalid facial state")
        energy=state.get("energy")
        if type(energy) not in (int,float) or not math.isfinite(energy) or not 0<=energy<=1:
            raise ValueError("Invalid energy")
        code=MAP[state["viseme"]]
        if cues and cues[-1]["value"]==code:cues[-1]["end"]=index+1
        else:cues.append({"start":index,"end":index+1,"value":code})
    return {"schema":"videira-estimated-visemes/1","method":"word_estimates_espeak_ipa_audio_rms","audio_sha256":audio_sha256,
        "fps":30,"frames":len(states),"visemes":cues,"review_required":True,"neural_lipsync":False,"publication_authorized":False}

def qualify(root):
    root=private_root(root)
    # Only the explicitly approved local synthetic fixture is enabled.
    voice=root.parent/"production-v10"/"production-c8mha1bc"/"voice.wav"
    source=root/"viseme-imgoq4jx"
    receipt=json.loads((source/"receipt.json").read_text(encoding="utf-8"))
    if receipt.get("passed") is not True or receipt.get("neural_lipsync") is not False or receipt.get("audio_sha256")!=sha(voice):
        raise ValueError("Unverified preview source")
    states=json.loads((source/"visemes.json").read_text(encoding="utf-8"))
    with wave.open(str(voice),"rb") as f:duration=f.getnframes()/f.getframerate()
    track=compile_track(states,sha(voice),duration)
    work=Path(tempfile.mkdtemp(prefix="facial-handoff-",dir=root))
    file=work/"visemes.json";file.write_text(json.dumps(track,separators=(",",":")),encoding="utf-8")
    result={"passed":True,"frames":track["frames"],"cues":len(track["visemes"]),"distinct_codes":len({x["value"] for x in track["visemes"]}),"artifact":work.name,"track_sha256":sha(file),"audio_sha256":track["audio_sha256"],"neural_lipsync":False,"review_required":True}
    (work/"receipt.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    return result
