"""Bounded original narrative templates; no claims generated or fact verification implied."""
from .character_profile import normalize,identity,direction
from .design_to_motion import require
from .neural_voice import PRESETS
TEMPLATES={
 "advertisement":[("studio","medium","confident"),("city","wide","explain"),("studio","close","curious"),("forest","orbit","calm"),("studio","medium","explain"),("city","wide","confident")],
 "documentary":[("forest","wide","curious"),("studio","medium","explain"),("city","orbit","curious"),("forest","medium","calm"),("studio","close","explain"),("forest","wide","calm")],
 "animation":[("studio","wide","curious"),("forest","orbit","calm"),("city","medium","explain"),("forest","close","curious"),("city","orbit","confident"),("studio","wide","calm")]}
BEDS={"studio":"room-bed","forest":"forest-bed","city":"city-bed"}
def compile_template(kind,profile,lines):
    require(isinstance(kind,str) and kind in TEMPLATES,"invalid template")
    require(isinstance(lines,list) and len(lines)==6,"six original reviewed narration lines required")
    require(all(isinstance(x,str) and 1<=len(x.strip())<=100 and all(ord(c)>=32 for c in x) for x in lines),"invalid line")
    p=normalize(profile)
    return {"schema":2,"template":kind,"fps":12,"width":540,"height":960,"frames":360,
            "profile":p,"identity_sha256":identity(p),"stage_variant":"pro",
            "scenes":[dict(start=i*60,end=(i+1)*60,environment=env,direction=dict(shot=shot,acting=acting),
                     text=lines[i].strip(),delivery={"calm":"calm","confident":"energetic","curious":"neutral","explain":"neutral"}[acting],ambience=BEDS[env])
                     for i,(env,shot,acting) in enumerate(TEMPLATES[kind])]}
def validate_story(p):
    require(isinstance(p,dict) and p.get("schema")==2 and isinstance(p.get("scenes"),list),"invalid story")
    require(p==compile_template(p["template"],p["profile"],[x["text"] for x in p["scenes"]]),"story contract mismatch")
    return p
