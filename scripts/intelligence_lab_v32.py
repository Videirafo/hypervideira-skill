"""Original 15-second cinematic preview director. No automatic publication."""
import argparse, json, hashlib, math
from pathlib import Path
from .character_profile import normalize, identity, DEFAULT, direction
from .intelligence_lab_v16 import require, sha, write_json
from .sound_design import EFFECTS

FPS=12
PROFILE=dict(DEFAULT,hair_style="curly",outfit="jacket",accessory="scarf",shirt="#155E75",accent="#DAB478",fabric="woven")
SCENES=[
 ("studio","close","curious","Uma ideia pode mudar tudo.","calm",.92,"room-bed"),
 ("forest","wide","explain","A natureza ensina a criar.","neutral",1.0,"forest-bed"),
 ("city","orbit","confident","Imagine o que vem depois!","energetic",1.08,"city-bed"),
]
def reference_receipt(path,approved=False):
    p=Path(path)
    require(approved is True and p.suffix.lower() in (".png",".jpg",".jpeg",".webp") and p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=20*1024*1024,"authorized local image required")
    return {"sha256":sha(p),"authorization":"operator_attested","use":"manual_visual_reference","likeness_verified":False}
def build_plan(profile=None,reference=None):
    profile=normalize(profile or PROFILE)
    if reference is not None:
        require(reference.get("authorization")=="operator_attested" and reference.get("use")=="manual_visual_reference" and reference.get("likeness_verified") is False and isinstance(reference.get("sha256"),str) and len(reference["sha256"])==64,"invalid reference receipt")
    scenes=[]
    for i,(env,shot,acting,line,delivery,speed,bed) in enumerate(SCENES):
        scenes.append({"id":i,"start":i*60,"end":(i+1)*60,"environment":env,"direction":direction({"shot":shot,"acting":acting}),"text":line,"delivery":delivery,"speed":speed,"ambience":bed})
    return {"schema":"videira.cinema/1","fps":FPS,"width":540,"height":960,"frames":180,"profile":profile,"identity_sha256":identity(profile),"reference":reference,"voice":"pf_dora","stage":"pro","scenes":scenes,"director":"deterministic_template","publication_authorized":False}
def validate_plan(p):
    require(isinstance(p,dict) and p==build_plan(p["profile"],p.get("reference")),"modified or unsupported plan")
    return p
def sound_plan(p,tracks):
    validate_plan(p)
    require(len(tracks)==3,"three voice tracks required")
    events=[{"kind":s["ambience"],"frame":s["start"],"gain":.12,"pan":0} for s in p["scenes"]]
    events.extend([{"kind":"chime","frame":0,"gain":.12,"pan":-.2},{"kind":"whoosh","frame":58,"gain":.18,"pan":.3},{"kind":"whoosh","frame":118,"gain":.18,"pan":-.3}])
    voices=[{"role":"voice","path":name,"start":s["start"]+3,"gain":.85,"rights_ok":True,"language":"pt-BR","listening_approved":False} for s,name in zip(p["scenes"],tracks)]
    return {"fps":12,"frames":180,"channels":2,"tracks":voices,"events":events}
def main():
    a=argparse.ArgumentParser();a.add_argument("output");a.add_argument("--reference");a.add_argument("--approve-reference",action="store_true");x=a.parse_args()
    r=reference_receipt(x.reference,x.approve_reference) if x.reference else None
    write_json(x.output,build_plan(reference=r))
if __name__=="__main__":main()
