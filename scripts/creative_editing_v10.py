"""V2–V10: offline editorial bridge, bounded native studio subset."""
import argparse
import copy
import importlib.util
import json
import math
from pathlib import Path
import sys

from scripts.creative_studio import produce
from scripts.design_av import compile_av
from scripts.design_world import DEFAULT, SKINS
from scripts.sound_design import EFFECTS, mix

HERE=Path(__file__).resolve().parents[1]/"skills/creative-motion/creative-editing"
spec=importlib.util.spec_from_file_location("creative_editing_validator",HERE/"validate.py")
validator=importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)

STYLES={"energy":"commercial","reflection":"documentary","technology":"neon","cinematic":"cinematic","delicate":"commercial"}
ACTING={"dynamism":("happy","wave"),"dialogue":("focused","explain"),"telepathy":("neutral","still")}
# Authored presets, not inferred expressions or actual dialogue synthesis.
LIBRARY={
    "tutorial":["Problema","Demonstração","Resultado"],
    "storytelling":["Conflito","Descoberta","Resolução"],
    "commercial":["Necessidade","Solução","Próximo passo"],
    "dialogue":["Pergunta","Contraponto","Resposta"],
}
EVENT_MAP={"movement":"whoosh","impact":"impact","mechanical":"click","typing":"click","reaction":"chime"}

def require(ok,msg):
    if not ok:raise ValueError(msg)

def split_cut(boundary,lead,kind,frames):
    """Return frame intervals for two adjacent audio clips; never fabricate media."""
    require(all(type(x) is int for x in (boundary,lead,frames)) and 0<boundary<frames and lead>0,"invalid cut")
    require(kind in ("J","L"),"unknown split cut")
    cut=boundary-lead if kind=="J" else boundary+lead
    require(0<cut<frames,"cut outside timeline")
    return {"type":kind,"pictureCut":boundary,"audioCut":cut,"left":[0,cut],"right":[cut,frames],"requiresSourceHandles":True}

def compose(p):
    errors=validator.validate(p)
    require(not errors,"; ".join(errors))
    require(12<=p["fps"]<=30 and p["durationFrames"]<=p["fps"]*60,"studio budget")
    # Reject unsupported media rather than silently lose tracks or cuts.
    require(not p["assets"] and not p["audio"] and not p["jCuts"],"media-bearing plans require reviewed audio conform adapter")
    fps=p["fps"];n=p["durationFrames"];w=p["width"];h=p["height"]
    project={"storyboard":{"version":1,"fps":fps,"canvas":{"width":w,"height":h},"states":[{"frame":0,"layers":[]},{"frame":n-1,"layers":[]}]},"worlds":[],"shots":[],"performances":[],"overlays":[]}
    events=[]
    emotion,pose=ACTING[p["format"]]
    for i,s in enumerate(p["scenes"]):
        start,end=s["start"],s["end"]
        require(set(s["layers"])<={"background","character","lettering","caption"},"unsupported insert/overlay asset")
        # One original host, no identity drift or fictional multi-character claims.
        project["worlds"].append(dict(DEFAULT,start=start,end=end,environment="creator-studio",skin=STYLES[p["palette"]],character="host",object=("phone","microphone","camera")[i%3],motion=pose))
        project["shots"].append(dict(start=start,camera="push" if i%2 else "parallax",transition="cut",frames=0,identityLock=True))
        project["performances"].append(dict(start=start,end=end,emotion=emotion,pose="rest" if pose=="still" else pose))
        if "lettering" in s["layers"]:
            text=s.get("title",s.get("intent",""))
            project["overlays"].append(dict(start=start,end=end,text=text,x=int(w*.08),y=int(h*.10),size=max(10,int(w*.045)),role="title",fade=min(6,(end-start)//2),color=SKINS[STYLES[p["palette"]]][-1]))
        for offset,kind,gain in [(0,"chime",.22),(fps,"whoosh",.32),(2*fps,"click",.20)]:
            frame=start+offset
            if frame+math.ceil(EFFECTS[kind]*fps)<=end:
                events.append(dict(frame=frame,kind=kind,gain=gain))
    for c in p["captions"]:
        project["overlays"].append(dict(start=c["start"],end=c["end"],text=c["text"],x=int(w*.08),y=int(h*.79),size=max(10,int(w*.04)),role="caption",fade=0))
    compile_av(project,True)
    return {"schema":1,"project":project,"sound":{"tracks":[],"events":events,"channels":2},"require_voice":False,"segmented":True}

def export(p,target):
    native=compose(p)
    require(target in ("vmotion-studio-bridge","motion-pro-design-av"),"unknown target")
    if target=="vmotion-studio-bridge":
        return native
    # Motion Pro worker accepts storyboard plus optional WAV, not the Studio wrapper.
    return native["project"]

def sample():
    p=json.loads((HERE/"templates/vertical-30s.json").read_text())
    p.update(fps=12,width=360,height=640,durationFrames=360,format="dynamism",palette="cinematic")
    p["scenes"]=[];p["captions"]=[]
    for i,(title,action) in enumerate([("Uma ideia","Apresentar uma ideia"),("Dê ritmo","Gesto de apresentação"),("Mostre detalhes","Apontar objeto"),("Crie emoção","Reação corporal"),("Sincronize o som","Movimento com foley"),("Conte uma história","Finalizar com gesto")]):
        start=i*60;end=start+60
        p["scenes"].append(dict(id=f"shot-{i}",start=start,end=end,intent=title,title=title,action=action,layers=["background","character","lettering","caption"]))
        p["captions"].append(dict(start=start,end=end,text=title))
    return p

def main():
    a=argparse.ArgumentParser()
    a.add_argument("action",choices=["sample","vmotion","motion-pro","render"])
    a.add_argument("output",type=Path)
    a.add_argument("--plan",type=Path)
    x=a.parse_args()
    p=json.loads(x.plan.read_text(encoding="utf-8")) if x.plan else sample()
    if x.action=="render":
        print(json.dumps(produce(compose(p),x.output.parent,x.output,preview=True),ensure_ascii=False))
    else:
        data=p if x.action=="sample" else export(p,"vmotion-studio-bridge" if x.action=="vmotion" else "motion-pro-design-av")
        with x.output.open("x",encoding="utf-8") as f:json.dump(data,f,ensure_ascii=False,indent=2)
if __name__=="__main__":main()