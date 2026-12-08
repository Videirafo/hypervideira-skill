"""Original 2D SVG articulated rig; deterministic frame-based preview, no external assets."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re

POSES = ("rest", "walk", "wave", "point", "explain")
EXPRESSIONS = ("neutral", "happy", "sad", "surprised", "focused")
VISEMES = {"closed": (8, 1), "A": (9, 8), "E": (11, 4), "O": (5, 8),
           "U": (4, 5), "M": (8, 1), "F": (9, 2)}
JOINTS = ("leftArm", "leftForearm", "rightArm", "rightForearm",
          "leftLeg", "leftShin", "rightLeg", "rightShin", "head")
DEFAULT_COLORS = {"skin":"#DDAA81","shirt":"#397D8B","pants":"#34495E","ink":"#1A1714","hair":"#4A4540"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def integer(value, low, high):
    require(type(value) is int and low <= value <= high, "invalid integer")
    return value


def compile_plan(plan):
    require(isinstance(plan, dict), "invalid plan")
    fps = integer(plan.get("fps"), 12, 60)
    frames = integer(plan.get("frames"), 1, fps * 60)
    colors = plan.get("colors", DEFAULT_COLORS)
    require(isinstance(colors, dict) and set(colors) == set(DEFAULT_COLORS)
            and all(isinstance(c, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", c)
                    for c in colors.values()), "invalid colors")
    def track(name, choices, contiguous):
        rows = plan.get(name, [])
        require(isinstance(rows, list) and len(rows) <= 1000, "invalid track")
        cursor, out = 0, []
        for row in rows:
            require(isinstance(row, dict) and set(row) == {"start","end","value"}, "invalid cue")
            start = integer(row["start"], cursor, frames-1)
            end = integer(row["end"], start+1, frames)
            require(isinstance(row["value"], str) and row["value"] in choices, "unknown cue")
            require(not contiguous or start == cursor, "pose track gap")
            out.append((start,end,row["value"]))
            cursor=end
        require(not contiguous or cursor == frames, "pose track incomplete")
        return out
    poses = track("poses", POSES, True)
    expressions = track("expressions", EXPRESSIONS, False)
    visemes = track("visemes", VISEMES, False)
    identity = hashlib.sha256(json.dumps(colors,sort_keys=True).encode()).hexdigest()
    return dict(fps=fps,frames=frames,colors=dict(colors),poses=poses,
                expressions=expressions,visemes=visemes,identity=identity)


def angles(pose, t):
    out = [0.0]*len(JOINTS)
    s = math.sin(2*math.pi*1.5*t)
    if pose == "walk":
        out = [-25*s, -10, 25*s, 10, 26*s, max(0,-s)*30,
               -26*s, max(0,s)*30, 2*s]
    elif pose == "wave":
        out[2],out[3],out[8] = -110, -28+18*s, -5
    elif pose == "point":
        out[2],out[3],out[8] = -88,-2,-4
    elif pose == "explain":
        out[0],out[1],out[2],out[3] = 40, 20+10*s, -40, -20+10*s
    return out


def sample(compiled, frame):
    integer(frame,0,compiled["frames"]-1)
    fps = compiled["fps"]
    def active(rows, default):
        return next((v for a,b,v in rows if a<=frame<b),default)
    pose = active(compiled["poses"],"rest")
    expr = active(compiled["expressions"],"neutral")
    viseme = active(compiled["visemes"],"closed")
    start = next(a for a,b,v in compiled["poses"] if a<=frame<b)
    motion = angles(pose,(frame-start)/fps)
    blend = min(1,(frame-start)/max(1,round(fps*.2)))
    if start and blend<1:
        a,b,previous = next(row for row in compiled["poses"] if row[1]==start)
        prior = angles(previous,(start-1-a)/fps)
        motion = [x+(y-x)*blend for x,y in zip(prior,motion)]
    blink = (frame % max(1,round(fps*3.5))) >= round(fps*3.35)
    return dict(angles=[round(x,3) for x in motion], mouth=VISEMES[viseme],
                expression=expr, blink=blink, pose=pose)


def svg(colors):
    c=colors
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 640" role="img" aria-label="Original articulated cartoon">
<rect width="360" height="640" fill="#EFE3C8"/>
<ellipse cx="180" cy="518" rx="82" ry="13" fill="#D6C29C"/>
<g transform="translate(180 325)" stroke="{c["ink"]}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round">
<g id="leftLeg" transform="translate(-24 71)"><rect x="-12" y="-8" width="24" height="61" rx="11" fill="{c["pants"]}"/><g id="leftShin" transform="translate(0 50)"><rect x="-11" y="-7" width="22" height="62" rx="10" fill="{c["pants"]}"/><path d="M-13 47 H13 L22 61 H-13 Z" fill="{c["ink"]}"/></g></g>
<g id="rightLeg" transform="translate(24 71)"><rect x="-12" y="-8" width="24" height="61" rx="11" fill="{c["pants"]}"/><g id="rightShin" transform="translate(0 50)"><rect x="-11" y="-7" width="22" height="62" rx="10" fill="{c["pants"]}"/><path d="M-13 47 H13 L22 61 H-13 Z" fill="{c["ink"]}"/></g></g>
<g id="leftArm" transform="translate(-43 -20)"><rect x="-11" y="-8" width="22" height="52" rx="10" fill="{c["shirt"]}"/><g id="leftForearm" transform="translate(0 40)"><rect x="-9" y="-5" width="18" height="43" rx="9" fill="{c["skin"]}"/><circle cy="39" r="11" fill="{c["skin"]}"/></g></g>
<g id="rightArm" transform="translate(43 -20)"><rect x="-11" y="-8" width="22" height="52" rx="10" fill="{c["shirt"]}"/><g id="rightForearm" transform="translate(0 40)"><rect x="-9" y="-5" width="18" height="43" rx="9" fill="{c["skin"]}"/><circle cy="39" r="11" fill="{c["skin"]}"/></g></g>
<path d="M-43 -28 Q0 -43 43 -28 L31 76 H-31 Z" fill="{c["shirt"]}"/>
<g id="head" transform="translate(0 -40)"><rect x="-12" y="-16" width="24" height="23" rx="6" fill="{c["skin"]}"/><ellipse cy="-58" rx="45" ry="51" fill="{c["skin"]}"/><path d="M-45 -63 Q-49 -116 0 -114 Q47 -112 45 -65 L27 -89 -20 -86 Z" fill="{c["hair"]}"/>
<g id="eyes" fill="{c["ink"]}" stroke="none"><ellipse cx="-16" cy="-60" rx="4" ry="5"/><ellipse cx="16" cy="-60" rx="4" ry="5"/></g>
<g id="brows" fill="none"><path id="browLeft" d="M-24 -73 L-8 -73"/><path id="browRight" d="M8 -73 L24 -73"/></g>
<ellipse id="mouth" cy="-36" rx="8" ry="1" fill="{c["ink"]}" stroke="none"/></g></g></svg>'''


def preview(plan):
    compiled=compile_plan(plan)
    timeline=[sample(compiled,f) for f in range(compiled["frames"])]
    data=json.dumps({"fps":compiled["fps"],"timeline":timeline,"joints":JOINTS},separators=(",",":"))
    return '''<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Character rig preview</title><style>
body{margin:0;background:#000;color:#fff;font:16px system-ui;display:grid;justify-items:center}main{width:min(100vw,360px)}svg{width:100%;height:auto;display:block}button{padding:12px;margin:8px;border-radius:8px}output{display:block;padding:8px}</style><main>'''+svg(compiled["colors"])+'''<button id="play">Play / Restart</button><button id="pause">Pause</button><output id="status"></output></main><script>
const model='''+data+''';
const elements=model.joints.map(id=>document.getElementById(id));
const base=elements.map(el=>el.getAttribute("transform"));
const mouth=document.getElementById("mouth"),eyes=document.getElementById("eyes");
const brows=[document.getElementById("browLeft"),document.getElementById("browRight")];
const status=document.getElementById("status");
let start=null,request=0,last=-1;
function show(i){const p=model.timeline[i];elements.forEach((el,j)=>el.setAttribute("transform",base[j]+" rotate("+p.angles[j]+")"));
mouth.setAttribute("transform","translate(0 -36) scale("+p.mouth[0]/8+" "+p.mouth[1]+") translate(0 36)");
eyes.setAttribute("transform",p.blink?"translate(0 -60) scale(1 .15) translate(0 60)":"");
const angle=p.expression==="focused"?14:p.expression==="sad"?-12:p.expression==="happy"?-5:0;
brows.forEach((el,j)=>el.setAttribute("transform","rotate("+(j? -angle:angle)+" "+(j?16:-16)+" -73)"+(p.expression==="surprised"?" translate(0 -5)":"")));
status.textContent=(i/model.fps).toFixed(2)+" s — "+p.pose+" / "+p.expression;
}
function tick(now){if(start===null)start=now;const i=Math.min(model.timeline.length-1,Math.floor((now-start)*model.fps/1000));if(i!==last){show(i);last=i;}if(i<model.timeline.length-1)request=requestAnimationFrame(tick);}
document.getElementById("play").onclick=()=>{cancelAnimationFrame(request);start=null;last=-1;request=requestAnimationFrame(tick);};
document.getElementById("pause").onclick=()=>cancelAnimationFrame(request);
show(0);</script></html>'''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    try:
        require(args.plan.stat().st_size<=256*1024,"oversized plan")
        require(args.output.suffix.lower()==".html","HTML output required")
        plan=json.loads(args.plan.read_text(encoding="utf-8"))
        html=preview(plan)
        with args.output.open("x",encoding="utf-8") as f:f.write(html)
        print(json.dumps({"html_created":True,"browser_reviewed":False,"phonemes_detected":False}))
    except (OSError,ValueError,TypeError):
        parser.exit(2,"Character preview rejected\n")


if __name__=="__main__":
    main()
