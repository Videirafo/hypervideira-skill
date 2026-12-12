"""Bounded local creative planning; no network, dispatch or media generation claims."""
import argparse
from datetime import date, timedelta
import hashlib
import json
import math
from .creative_validator import load_project, identifier
from .editorial_plan import performance

def require(ok, message):
    if not ok:
        raise ValueError(message)

def txt(v):
    return isinstance(v, str) and 0 < len(v.strip()) <= 3000

def integer(v, lo, hi):
    return type(v) is int and lo <= v <= hi

def digest(v):
    return hashlib.sha256(json.dumps(v, sort_keys=True, ensure_ascii=True, allow_nan=False).encode()).hexdigest()

def hook(data):
    # All timing is in frames at 30 fps, based on measured source and narration.
    total, freeze, bridge, payoff, cta = (data[k] for k in ("total", "freeze", "bridge_end", "payoff_frames", "cta_frames"))
    require(all(integer(n, 1, 900) for n in (total, freeze, bridge, payoff, cta)), "invalid frame count")
    require(freeze < bridge and bridge + payoff < total - cta and 60 <= cta <= 90, "invalid timing")
    return [{"id": n, "start": a, "end": b} for n,a,b in (
        ("tension", 0, freeze), ("bridge_hold", freeze, bridge),
        ("payoff", bridge, bridge+payoff), ("product", bridge+payoff, total-cta),
        ("cta", total-cta, total))]

def paper(data):
    names = data["layers"]
    require(isinstance(names,list) and 2 <= len(names) <= 24 and all(identifier(x) for x in names)
            and len(set(names)) == len(names), "invalid layers")
    frames = data.get("frames",150)
    hold = data.get("hold_frames",39)
    require(integer(frames,60,900) and integer(hold,15,frames-1) and frames-hold >= len(names), "invalid duration")
    end = frames-hold
    return {"camera":"locked", "duration_frames":frames, "hold_start":end,
            "layers":[{"id": n, "enter": i*end//len(names), "settled": (i+1)*end//len(names)}
                      for i,n in enumerate(names)],
            "living_hold":["subtle ambient motion", "preserve layer identity and composition"]}

def ugc(data):
    fields = ("product", "character", "outfit", "location", "action", "dialogue", "language")
    require(all(txt(data.get(k)) for k in fields), "missing UGC brief")
    seconds = data["seconds"]
    require(integer(seconds,4,30), "invalid duration")
    require(data.get("rights_reviewed") is True and data.get("claims_reviewed") is True, "review required")
    require(len(data["dialogue"].split()) <= seconds*2, "dialogue exceeds preliminary speaking budget")
    return {"duration_seconds":seconds,"aspect_ratio":"9:16","product_lock":data["product"],
            "character":data["character"],"outfit":data["outfit"],"location":data["location"],
            "camera":"natural smartphone medium close-up","lighting":"available daylight",
            "action":data["action"],"dialogue":data["dialogue"],"language":data["language"],
            "avoid":["warped product","artificial skin","incorrect lip sync","fabricated experience"],
            "review":["actual speaking duration","label fidelity","hands","audio alignment","AI and ad disclosure"]}

def cartoon(data):
    speakers, lines, duration = data["speakers"], data["lines"], data["frames"]
    require(integer(duration,1,5400) and isinstance(speakers,list) and 1 <= len(speakers) <= 16
            and all(identifier(s) for s in speakers) and len(set(speakers)) == len(speakers), "invalid cast")
    require(isinstance(lines,list) and 1 <= len(lines) <= 500 and data.get("audio_rights_reviewed") is True, "invalid audio")
    cues = {s:[] for s in speakers}
    for line in lines:
        s,a,b = line["speaker"],line["start"],line["end"]
        require(isinstance(s,str) and s in cues and integer(a,0,duration-1) and integer(b,a+1,duration)
                and txt(line.get("text")), "invalid cue")
        cues[s].append({"start":a,"end":b,"text":line["text"]})
    for track in cues.values():
        track.sort(key=lambda c:c["start"])
        require(all(a["end"] <= b["start"] for a,b in zip(track,track[1:])), "speaker overlap")
    return {"duration_frames":duration,"tracks":cues,"audio":"preserve_authorized_source",
            "rig_controls":["torso","head","eyes","eyelids","brows","mouth","arms","hands"],
            "mouth_outside_cues":"closed","alignment":"supplied_cues_not_phoneme_verified"}

SECURITY = {
    "01-seguranca.md":["credential storage","server-only secrets and rotation","sensitive data encryption"],
    "02-autenticacao.md":["session expiry and logout","account recovery and MFA","server-side role checks"],
    "03-protecao-de-dados.md":["data inventory and retention","tenant isolation and row policies","access and deletion workflows"],
    "04-mapa-de-ameacas.md":["trust boundaries","abuse cases and mitigations","authorized nonproduction tests"],
    "05-checklist-lancamento.md":["dependency and secret scans","authorization and isolation tests","restore and rollback evidence","release revision and approval"],
}

def security(data):
    require(identifier(data.get("project")),"invalid project alias")
    return {name: "# "+name[:-3]+"\n\nProject alias: "+data["project"]+"\n\n"+
            "\n".join("- [ ] "+item+" | evidence: pending | owner: pending" for item in items)
            +"\n\nStatus: NOT VERIFIED\n" for name,items in SECURITY.items()}

def calendar(data):
    start = date.fromisoformat(data["start"])
    topics = data["topics"]
    require(isinstance(topics,list) and len(topics)==20 and all(txt(t) for t in topics)
            and len({t.strip().casefold() for t in topics})==20,"20 distinct topics required")
    # Four weeks, five posts per week; explicit alternative to the source's launch schedule.
    return [{"day":(start+timedelta(days=7*(i//5)+i%5)).isoformat(),
             "format":"carousel" if i%5 in (0,2,4) else "vertical-video",
             "topic":t,"status":"draft","fact_review":"pending","publication":"not_authorized"}
            for i,t in enumerate(topics)]

def handoff(data):
    require(identifier(data.get("project")) and data.get("engine") in ("svg","ffmpeg","native"),
            "invalid target")
    require(isinstance(data.get("payload"),dict),"invalid payload")
    return {"project":data["project"],"engine":data["engine"],"payload":data["payload"],
            "payload_sha256":digest(data["payload"]),"cost_ceiling":0,"dispatch":"not_authorized",
            "native_validation":"pending","review_required":True}

OPERATIONS = {"paper":paper,"ugc":ugc,"hook":hook,"cartoon":cartoon,"security":security,
              "calendar":calendar,"metrics":lambda d:performance(d["metrics"]),"handoff":handoff}
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=OPERATIONS)
    p.add_argument("input")
    a=p.parse_args(argv)
    try:
        data=load_project(a.input)
        require(isinstance(data,dict),"expected object")
        result=OPERATIONS[a.operation](data)
        print(json.dumps({"schema":1,"operation":a.operation,"result":result,"result_sha256":digest(result),
                          "rendered":False,"external_execution":False,"review_required":True},indent=2,ensure_ascii=True,allow_nan=False))
        return 0
    except (OSError,ValueError,TypeError,KeyError,OverflowError) as exc:
        print(json.dumps({"decision":"NO-GO","error_type":type(exc).__name__}))
        return 1
