"""Original portable vector-world library; deterministic direction, no external assets."""
import math
import re
import unicodedata
from .design_to_motion import require, integer

ENV = {
    "beach": "praia mar oceano litoral areia ondas",
    "waterfall": "cachoeira cascata queda agua rio",
    "mountains": "montanha montanhas serra alpes vale trilha",
    "creator-studio": "tiktok reels gravacao influencer criador estudio",
    "nightclub": "boate discoteca balada dj danca pista",
    "city": "cidade predio rua avenida metropole",
    "forest": "floresta bosque mata arvore natureza",
    "space": "espaco galaxia planeta astronauta universo",
    "office": "escritorio codigo software computador sistema",
    "workshop": "oficina mecanico motor carro veiculo",
    "clinic": "clinica paciente medico hospital veterinaria",
    "classroom": "escola aula professor aluno estudo",
    "pool": "piscina natacao nadador nadar",
    "neutral": "",
}
SKINS = {
    "cinematic": ("#102C44","#346C82","#79A9AB","#F3C77C","#EAF0EA"),
    "documentary": ("#223A3F","#45635E","#92A087","#E3C69D","#F4F0E3"),
    "commercial": ("#28213E","#735D86","#BD9FAF","#F0C8A4","#FFF4E5"),
    "education": ("#273D60","#5379A8","#A5CDD3","#FFCB69","#F5F9F9"),
    "noir": ("#141725","#303B55","#60738D","#D4A95E","#F1E6D9"),
    "neon": ("#161334","#352D73","#347D96","#F17BC2","#B0FAF4"),
}
CAST = {"host":"apresentador apresentadora narrador narradora pessoa",
        "explorer":"explorador viajante aventureiro trilha",
        "creator":"influencer criador tiktok reels",
        "mechanic":"mecanico mecanica oficina",
        "scientist":"cientista pesquisador laboratorio",
        "teacher":"professor professora docente aula",
        "doctor":"medico medica veterinario veterinaria",
        "swimmer":"nadador nadadora natacao piscina"}
OBJECTS = {"camera":"camera video gravacao tiktok",
           "phone":"celular telefone smartphone reels",
           "bottle":"perfume frasco garrafa cosmetico",
           "book":"livro caderno leitura estudo",
           "car":"carro veiculo motor oficina",
           "computer":"computador software codigo notebook",
           "plant":"planta arvore floresta",
           "microphone":"microfone dj narracao locucao",
           "board":"quadro aula escola"}
MOTIONS = ("still", "explain", "wave", "walk")
DEFAULT = {"environment":"neutral","skin":"cinematic","character":"none",
           "object":"none","motion":"still"}


def words(text):
    require(isinstance(text,str) and len(text)<=6000,"invalid narration")
    return set(re.findall(r"[a-z0-9]+",unicodedata.normalize("NFKD",text.lower())
                          .encode("ascii","ignore").decode()))


def suggest(text, previous=None):
    tokens=words(text)
    previous=previous or DEFAULT
    def choose(table,fallback):
        scores=[(len(tokens & set(v.split())),k) for k,v in table.items()]
        top=max(n for n,k in scores)
        winners=[k for n,k in scores if n==top and n>0]
        return (winners[0] if len(winners)==1 else fallback, len(winners)>1)
    env,amb=choose(ENV,previous["environment"])
    char,amb2=choose(CAST,previous["character"] if env==previous["environment"] else "none")
    obj,amb3=choose(OBJECTS,"none")
    skin="noir" if tokens & {"terror","medo","sombrio"} else (
         "neon" if env=="nightclub" else "commercial" if env=="creator-studio" or obj=="bottle"
         else "education" if env=="classroom" else "documentary" if env in ("beach","waterfall","mountains","forest")
         else "cinematic")
    motion="walk" if tokens & {"caminha","caminhar","andando"} else "wave" if tokens & {"acena","acenar"} else "explain" if char!="none" else "still"
    evidence=sorted(tokens & set(" ".join([*ENV.values(),*CAST.values(),*OBJECTS.values()]).split()))
    return {"world":dict(environment=env,skin=skin,character=char,object=obj,motion=motion),
            "evidence":evidence,"review":amb or amb2 or amb3 or not evidence}


def validate_worlds(value, frames):
    require(isinstance(value,list) and len(value)<=40,"invalid world track")
    result=[];last=0
    for s in value:
        require(isinstance(s,dict) and set(s)=={"start","end",*DEFAULT},"invalid world fields")
        start=integer(s["start"],last,frames-1);end=integer(s["end"],start+1,frames)
        for key,allowed in (("environment",ENV),("skin",SKINS),("character",[*CAST,"none"]),
                            ("object",[*OBJECTS,"none"]),("motion",MOTIONS)):
            require(isinstance(s[key],str) and s[key] in allowed,"unsupported world choice")
        result.append(dict(s));last=end
    return result


def plan_script(paragraphs, fps=24, seconds=2):
    require(isinstance(paragraphs,list) and 1<=len(paragraphs)<=8,"one to eight scenes")
    fps=integer(fps,12,30);seconds=integer(seconds,1,3)
    step=fps*seconds;worlds=[];review=[];prev=None
    for i,text in enumerate(paragraphs):
        require(isinstance(text,str) and text.strip(),"empty scene")
        choice=suggest(text,prev);prev=choice["world"]
        worlds.append(dict(start=i*step,end=(i+1)*step,**prev))
        review.append(dict(scene=i+1,evidence=choice["evidence"],review=choice["review"]))
    storyboard=dict(version=1,fps=fps,canvas=dict(width=360,height=640),states=[
        dict(frame=0,layers=[]),dict(frame=len(worlds)*step-1,layers=[])])
    # V4 raw budget: even the longest allowed plan must fit 512 MiB.
    require(360*640*3*len(worlds)*step<=512*1024*1024,"plan exceeds raw frame budget")
    return {"storyboard":storyboard,"worlds":worlds,"directionReview":review}


def active_world(worlds,frame):
    return next((s for s in worlds if s["start"]<=frame<s["end"]),None)


class Drawing:
    def __init__(self,w,h):
        self.w,self.h=w,h;self.shapes=[]
    def add(self,kind,xy,color,group):
        self.shapes.append((kind,tuple(xy),color,group))
    def rect(self,x,y,w,h,c,g="setting"):self.add("rect",(x,y,x+w,y+h),c,g)
    def oval(self,x,y,w,h,c,g="setting"):self.add("ellipse",(x,y,x+w,y+h),c,g)
    def poly(self,pts,c,g="setting"):self.add("polygon",tuple(pts),c,g)
    def image(self):
        from PIL import Image,ImageDraw
        im=Image.new("RGB",(self.w,self.h));d=ImageDraw.Draw(im)
        for kind,xy,c,g in self.shapes:
            if kind=="polygon":d.polygon(xy,fill=c)
            elif kind=="rect":d.rectangle(xy,fill=c)
            else:d.ellipse(xy,fill=c)
        return im
    def svg(self):
        lines=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}">']
        previous=None
        for kind,xy,c,g in self.shapes:
            if g!=previous:
                if previous is not None:lines.append("</g>")
                lines.append(f'<g data-layer="{g}">');previous=g
            if kind=="polygon":
                coords=" ".join(f"{x:.2f},{y:.2f}" for x,y in xy)
                lines.append(f'<polygon points="{coords}" fill="{c}"/>')
            else:
                x,y,X,Y=xy
                attr=(f'x="{x:.2f}" y="{y:.2f}" width="{X-x:.2f}" height="{Y-y:.2f}"' if kind=="rect" else
                      f'cx="{(x+X)/2:.2f}" cy="{(y+Y)/2:.2f}" rx="{(X-x)/2:.2f}" ry="{(Y-y)/2:.2f}"')
                lines.append(f'<{kind} {attr} fill="{c}"/>')
        if previous is not None:lines.append("</g>")
        return "\n".join(lines+["</svg>"])+"\n"


def build_world(spec,w,h,t,identity_lock=False,performance=None):
    a,b,c,accent,light=SKINS[spec["skin"]];env=spec["environment"];d=Drawing(w,h)
    U=min(w,h);drift=math.sin(t*1.3)*.02*w
    d.rect(0,0,w,h,a,"sky")
    d.oval(.67*w,.12*h,.15*U,.15*U,accent,"sky")
    if env in ("beach","waterfall","mountains","forest"):
        for i,col in enumerate((b,c,b)):
            y=(.38+i*.12)*h
            pts=[(-w*.1,h)]+[(x*w/8,y+math.sin(x*1.6+i)*.08*h) for x in range(-1,10)]+[(w*1.1,h)]
            d.poly(pts,col,"distance")
        if env=="beach":
            d.rect(0,.51*h,w,.24*h,b,"water")
            for j in range(5):
                y=(.54+j*.038)*h
                pts=[(x*w/12,y+math.sin(x*.9+t*2+j)*.007*h) for x in range(13)]
                d.poly(pts+[(x,y+.007*h) for x,y in reversed(pts)],light,"water")
            d.poly([(0,.72*h),(w,.65*h),(w,h),(0,h)],accent,"ground")
        elif env=="waterfall":
            d.poly([(.30*w,.38*h),(.68*w,.33*h),(.61*w,.76*h),(.35*w,.78*h)],a,"rocks")
            d.poly([(.43*w,.37*h),(.56*w,.36*h),(.64*w,.77*h),(.38*w,.77*h)],c,"water")
            for j in range(8):
                yy=(.38+(j*.06+t*.13)%.35)*h
                d.rect(.46*w+math.sin(j)*.035*w,yy,.017*w,.035*h,light,"water")
            d.oval(.17*w,.73*h,.66*w,.12*h,b,"pool")
            d.oval(.27*w,.76*h,.48*w,.04*h,light,"pool")
        elif env=="forest":
            for i in range(8):
                x=(i+.2)*w/8+drift;y=(.45+(i%3)*.04)*h
                d.rect(x,y,.025*w,.3*h,a,"trees")
                d.poly([(x+.012*w,y-.16*h),(x-.09*w,y+.1*h),(x+.11*w,y+.1*h)],b,"trees")
        else:
            d.poly([(.03*w,.58*h),(.36*w,.23*h),(.61*w,.58*h)],a,"mountains")
            d.poly([(.24*w,.36*h),(.36*w,.23*h),(.47*w,.36*h),(.36*w,.33*h)],light,"snow")
    elif env=="space":
        for i in range(45):
            x=(i*173%997)/997*w;y=(i*113%991)/991*.72*h
            d.oval(x,y,.006*U,.006*U,light,"stars")
        d.oval(.20*w,.24*h,.42*U,.42*U,c,"planet")
    elif env=="city":
        for i in range(9):
            x=i*w/8.5-w*.05+drift;y=(.30+(i*7%5)*.06)*h
            d.rect(x,y,.10*w,.76*h-y,b,"buildings")
            for j in range(4):d.rect(x+.025*w,y+.03*h+j*.06*h,.025*w,.025*h,accent,"windows")
    elif env=="pool":
        d.rect(0,.38*h,w,.46*h,b,"pool")
        for i in range(5):
            x=i*w/5
            d.poly([(x,.38*h),(x+.025*w,.38*h),(x+.13*w,.84*h),(x+.10*w,.84*h)],light,"lanes")
    else:
        d.rect(.07*w,.25*h,.86*w,.48*h,b,"walls")
        d.rect(.10*w,.28*h,.80*w,.40*h,a,"walls")
        if env=="nightclub":
            for i in range(5):
                x=(i+.5)*w/5
                d.poly([(x,.25*h),(x+.18*w*math.sin(t+i),.70*h),(x+.07*w,.70*h)],c if i%2 else accent,"lights")
            d.rect(.22*w,.56*h,.56*w,.12*h,b,"stage")
        elif env=="creator-studio":
            d.oval(.10*w,.32*h,.24*U,.24*U,light,"ringlight")
            d.oval(.13*w,.32*h+.03*U,.18*U,.18*U,a,"ringlight")
            d.rect(.20*w,.32*h+.24*U,.013*w,.18*h,c,"ringlight")
            d.rect(.62*w,.32*h,.22*w,.25*h,c,"monitor")
        else:
            for i in range(3):d.rect((.15+i*.24)*w,.34*h,.18*w,.20*h,c,"panels")
    if env!="beach":
        d.poly([(0,.79*h),(w,.79*h),(w,h),(0,h)],b,"foreground")
    # One stable rig, anchored by feet. Proportions use the shorter canvas dimension.
    char=spec["character"];obj=spec["object"]
    if char!="none":
        from .design_performance import arm_pose
        pose=performance['pose'] if performance else spec['motion']
        S=U*.0035;cx=w*(.35 if obj!="none" else .50);cy=.83*h
        if pose=="walk":cx+=math.sin(t*2)*.06*w
        swing=math.sin(t*4)*16 if pose not in ("still","rest") else 0
        skin={"doctor":"#A96E4C","mechanic":"#B98461","explorer":"#D29A70"}.get(char,"#E1AD83")
        shirt=light if char in ("doctor","scientist") else c
        ink="#263345" if identity_lock else a
        if identity_lock:
            shirt={"host":"#54768B","explorer":"#758B62","creator":"#A76B99","mechanic":"#376576","scientist":"#E1E8E9","teacher":"#956970","doctor":"#E1E8E9","swimmer":"#367B9C"}[char]
        def R(x,y,ww,hh,col,g):d.rect(cx+x*S,cy+y*S,ww*S,hh*S,col,g)
        def E(x,y,ww,hh,col,g):d.oval(cx+x*S,cy+y*S,ww*S,hh*S,col,g)
        def limb(x,y,X,Y,thick,col,g):
            dx,dy=X-x,Y-y;length=math.hypot(dx,dy);nx=-dy/length*thick/2;ny=dx/length*thick/2
            d.poly([(cx+(xx)*S,cy+(yy)*S) for xx,yy in ((x+nx,y+ny),(X+nx,Y+ny),(X-nx,Y-ny),(x-nx,y-ny))],col,g)
        E(-40,-8,80,13,a,"shadow")
        stride=swing*.45 if pose=="walk" else 0
        limb(-13,-55,-17+stride,-5,14,ink,"leg-left");limb(13,-55,17-stride,-5,14,ink,"leg-right")
        E(-27+stride,-8,25,10,ink,"feet");E(6-stride,-8,25,10,ink,"feet")
        R(-25,-108,50,57,shirt,"torso")
        R(-8,-121,16,15,skin,"neck")
        E(-24,-164,48,51,skin,"head");E(-25,-170,50,24,ink,"hair")
        eye_h=1 if identity_lock and (t+2.7)%3.7>3.55 else 5
        E(-14,-144,4,eye_h,ink,"eyes");E(10,-144,4,eye_h,ink,"eyes")
        if performance is None:
            R(-6,-130,12,2,ink,"mouth")
        else:
            emotion=performance["emotion"];mouth=performance["mouth"]
            if emotion in ("surprised","concerned"): 
                R(-16,-151,9,2,ink,"brows");R(7,-151,9,2,ink,"brows")
            elif emotion=="focused":
                limb(-16,-150,-7,-147,2,ink,"brows");limb(7,-147,16,-150,2,ink,"brows")
            if "viseme" in performance:
                mw,mh={"closed":(10,2),"A":(14,13),"E":(16,5),"O":(7,11),
                       "U":(5,7),"M":(12,2),"F":(12,3)}[performance["viseme"]]
                E(-mw/2,-129-mh/2,mw,mh,ink,"mouth")
            elif mouth>.03:
                height=2+12*mouth;E(-7,-131,14,height,ink,"mouth")
            elif emotion=="surprised":E(-4,-132,8,8,ink,"mouth")
            elif emotion in ("happy","sad","concerned"):
                sign=1 if emotion=="happy" else -1
                limb(-9,-130,-3,-130+3*sign,2,ink,"mouth")
                limb(-3,-130+3*sign,3,-130+3*sign,2,ink,"mouth")
                limb(3,-130+3*sign,9,-130,2,ink,"mouth")
            else:R(-6,-130,12,2,ink,"mouth")
        for side in (-1,1):
            sx=side*23;ex,ey,hx,hy=arm_pose(pose,side,swing)
            limb(sx,-102,ex,ey,12,shirt,"upper-arm");limb(ex,ey,hx,hy,10,skin,"forearm")
            E(hx-6,hy-6,12,12,skin,"hand")
    if obj!="none":
        x=w*(.70 if char!="none" else .5);y=.63*h;S=U*.22
        def R(X,Y,W,H,col):d.rect(x+X*S,y+Y*S,W*S,H*S,col,"object")
        def E(X,Y,W,H,col):d.oval(x+X*S,y+Y*S,W*S,H*S,col,"object")
        def P(pts,col):d.poly([(x+X*S,y+Y*S) for X,Y in pts],col,"object")
        if obj=="camera":
            R(-.5,-.3,1,.65,c);R(-.34,-.45,.3,.16,light);E(-.25,-.27,.5,.5,a);E(-.14,-.16,.28,.28,accent)
        elif obj=="phone":
            R(-.3,-.65,.6,1.25,a);R(-.24,-.55,.48,1.0,c);E(-.05,.48,.1,.1,light)
        elif obj=="bottle":
            R(-.3,-.35,.6,.85,accent);R(-.13,-.65,.26,.3,a);R(-.22,-.08,.44,.31,light)
        elif obj=="book":
            P([(-.6,-.4),(0,-.26),(.6,-.4),(.6,.5),(0,.62),(-.6,.5)],light);R(-.02,-.26,.04,.88,a)
        elif obj=="car":
            R(-.65,0,1.3,.36,accent);P([(-.45,0),(-.22,-.35),(.30,-.35),(.50,0)],c)
            E(-.49,.22,.28,.28,a);E(.23,.22,.28,.28,a)
        elif obj=="computer":
            R(-.55,-.45,1.1,.72,a);R(-.47,-.37,.94,.56,c);R(-.12,.27,.24,.16,light);R(-.38,.43,.76,.08,accent)
        elif obj=="plant":
            R(-.22,.15,.44,.40,accent);R(-.04,-.52,.08,.7,a);E(-.43,-.43,.46,.3,c);E(-.02,-.55,.45,.32,light)
        elif obj=="microphone":
            E(-.19,-.55,.38,.56,light);R(-.05,0,.1,.5,a);R(-.28,.5,.56,.07,c)
        elif obj=="board":
            R(-.58,-.45,1.16,.75,a);R(-.48,-.36,.96,.55,c);R(-.38,-.18,.7,.05,light)
    return d
