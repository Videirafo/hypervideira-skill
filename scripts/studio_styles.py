"""Style-first creative brief and review requirements. Advisory, never publish."""
import argparse
import json
from pathlib import Path
from .design_to_motion import require

STYLES={
    "code-motion":{
        "engine":"html-svg-motion","runtime":"svg/remotion",
        "assets":["original mascot","code panels","typography","cursor"],
        "motion":["focus highlight","code diff","mascot gesture","call to action"],
        "audio":["interface clicks","transitions"],
        "missing":["reusable code-panel timeline renderer integration"]},
    "dialogue-cartoon":{
        "engine":"articulated-vector","runtime":"svg/2.5d",
        "assets":["two original characters","layered environment","props"],
        "motion":["independent character acting","reaction","closeup","cut","prop motion"],
        "audio":["separate speaker tracks","foley","ambience"],
        "missing":["integrated dual-character scene renderer","speaker-bound phoneme alignment"]},
    "cinematic-3d":{
        "engine":"three-blender","runtime":"webgl2/blender",
        "assets":["consistent character","3D stage","materials"],
        "motion":["camera","rig","facial motion"],
        "audio":["narration","foley","ambience"],
        "missing":["artistic release approval","phoneme alignment"]}
}

def brief(style,seconds,voice):
    require(isinstance(style,str) and style in STYLES,"unknown style")
    require(type(seconds) is int and 6<=seconds<=60,"duration must be 6 to 60 seconds")
    require(type(voice) is bool,"voice flag required")
    p=STYLES[style]
    if style=="dialogue-cartoon":
        require(voice,"dialogue production requires separate speaker audio")
    return {"style":style,"engine":p["engine"],"runtime":p["runtime"],
            "delivery":{"width":720,"height":1280,"fps":30,"frames":seconds*30,"audio":True,"motion":True},
            "voice_required":voice,"assets":list(p["assets"]),"motion":list(p["motion"]),
            "audio":list(p["audio"]),"integration_pending":list(p["missing"]),
            "manual_review":["identity","art_direction","mobile_legibility","timing","audio_listening","rights"],
            "automatic_execution":False,"publication_authorized":False}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("style",choices=STYLES)
    p.add_argument("seconds",type=int);p.add_argument("--voice",action="store_true")
    a=p.parse_args();print(json.dumps(brief(a.style,a.seconds,a.voice),indent=2))
if __name__=="__main__":main()
