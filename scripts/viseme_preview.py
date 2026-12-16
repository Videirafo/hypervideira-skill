"""PT-BR phonetic mouth preview using estimated word times and measured voice energy."""
import json
import math
from pathlib import Path
import subprocess
import tempfile
import unicodedata
import wave
from .creative_production import private_root, sha
from .word_captions import validated

GROUPS={"closed":"bmp","round":"ouɔõʊʷ","wide":"eiɛɪẽĩj","open":"aɑæɐã","teeth":"fv","neutral":"tdnlszɲʃʒɡkɾʁ"}

def phonetic_shapes(ipa):
    result=[]
    for c in unicodedata.normalize("NFC",ipa):
        for group,letters in GROUPS.items():
            if c in letters:
                if not result or result[-1]!=group:result.append(group)
                break
    return result or ["neutral"]

def timeline(words,duration,phonemize,energy):
    words=validated(words,duration)
    count=math.ceil(duration*30)
    if len(energy)!=count:raise ValueError("Invalid audio envelope")
    result=[];i=0
    for f in range(count):
        t=(f+.5)/30
        if not math.isfinite(energy[f]) or not 0<=energy[f]<=1:raise ValueError("Invalid energy")
        while i<len(words) and t>=words[i]["end"]:i+=1
        shape="rest"
        if i<len(words) and words[i]["start"]<=t<words[i]["end"] and energy[f]>.015:
            w=words[i];shapes=w.get("shapes")
            if shapes is None:
                shapes=phonetic_shapes(phonemize(w["text"]));w["shapes"]=shapes
            p=(t-w["start"])/(w["end"]-w["start"])
            shape=shapes[min(len(shapes)-1,int(p*len(shapes)))]
        result.append({"frame":f,"viseme":shape,"energy":round(energy[f],4)})
    return result

def qualify(root):
    import numpy as np
    from PIL import Image,ImageDraw
    root=private_root(root);work=Path(tempfile.mkdtemp(prefix="viseme-",dir=root))
    base=root.parent/"production-v10"/"production-c8mha1bc"
    voice=base/"voice.wav"
    report=json.loads((root/"word-timing-assisted"/"words.json").read_text(encoding="utf-8"))
    if report["audio_sha256"]!=sha(voice):raise ValueError("Word timing does not match voice")
    with wave.open(str(voice),"rb") as f:
        if f.getnchannels()!=1 or f.getsampwidth()!=2:raise ValueError("Mono PCM16 required")
        rate=f.getframerate();samples=np.frombuffer(f.readframes(f.getnframes()),dtype="<i2").astype(float)/32768
    duration=len(samples)/rate
    if not 0<duration<=30:raise ValueError("Preview exceeds duration budget")
    energy=[min(1,float(np.sqrt(np.mean(samples[round(i*rate/30):max(round(i*rate/30)+1,round((i+1)*rate/30))]**2)))*4) for i in range(math.ceil(duration*30))]
    def phonemize(text):
        return subprocess.check_output(["espeak-ng","-q","-v","pt-br","--ipa=3","--stdin"],input=text.encode("utf-8"),timeout=5).decode("utf-8")
    plan=timeline(report["words"],duration,phonemize,energy)
    shapes={"rest":(20,3),"closed":(25,3),"round":(12,19),"wide":(30,8),"open":(22,24),"teeth":(24,7),"neutral":(18,10)}
    for state in plan:
        im=Image.new("RGB",(320,320),"#17283b");d=ImageDraw.Draw(im)
        d.ellipse((70,45,250,245),fill="#d5a17d");d.ellipse((104,113,120,129),fill="#251f23");d.ellipse((200,113,216,129),fill="#251f23")
        x,y=shapes[state["viseme"]];y=max(3,round(y*(.6+.4*state["energy"])))
        d.ellipse((160-x,188-y,160+x,188+y),fill="#542b35")
        if state["viseme"]=="teeth":d.rectangle((147,184,173,188),fill="#fff4df")
        im.save(work/f"frame{state['frame']:04}.png")
    out=work/"preview.mp4"
    subprocess.run(["ffmpeg","-v","error","-n","-framerate","30","-i",str(work/"frame%04d.png"),"-i",str(voice),"-c:v","libx264","-preset","ultrafast","-threads","2","-pix_fmt","yuv420p","-c:a","aac","-shortest",str(out)],check=True,timeout=60)
    data=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-show_entries","stream=codec_type,nb_read_frames,duration","-of","json",str(out)],timeout=20))
    video=next(s for s in data["streams"] if s["codec_type"]=="video")
    (work/"visemes.json").write_text(json.dumps(plan),encoding="utf-8")
    result={"passed":int(video["nb_read_frames"])==len(plan) and len({x["viseme"] for x in plan})>=4,"frames":len(plan),"distinct_visemes":len({x["viseme"] for x in plan}),"audio_sha256":sha(voice),"video_sha256":sha(out),"artifact":work.name,"method":"word_estimates_espeak_ipa_audio_rms","phoneme_times":"proportional_estimates","neural_lipsync":False,"visual_review_required":True,"publication_authorized":False}
    (work/"receipt.json").write_text(json.dumps(result,indent=2),encoding="utf-8");return result
