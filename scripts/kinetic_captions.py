"""Word-level animated ASS captions. ASR timing is estimated, not phoneme alignment."""
import json
from pathlib import Path
import subprocess
import tempfile
from .word_captions import validated
from .creative_production import private_root, sha

def ass_time(t):
    n=round(t*100)
    return f"{n//360000}:{n//6000%60:02}:{n//100%60:02}.{n%100:02}"

def escape(text):
    # No arbitrary ASS overrides or newlines from transcription.
    return text.replace("\\","").replace("{","").replace("}","")

def subtitles(words,duration,width=1080,height=1920):
    words=validated(words,duration)
    if (width,height) not in ((1080,1920),(1920,1080),(960,540)):raise ValueError("Unsupported frame")
    header=f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Kinetic,DejaVu Sans,{round(width*.063)},&H00FFFFFF,&H0000D9FF,&H00101010,&H80000000,-1,0,0,0,100,100,0,0,1,4,1,2,70,70,{round(height*.14)},1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines=[]
    for w in words:
        a,b=w["start"],w["end"]
        if round(b*100)<=round(a*100):raise ValueError("Word shorter than output timing resolution")
        # Scale animation operates only within its own word interval.
        ms=min(120,max(10,round((b-a)*500)))
        tag=r"{\fscx88\fscy88\t(0,"+str(ms)+r",\fscx108\fscy108)\t("+str(ms)+","+str(ms*2)+r",\fscx100\fscy100)}"
        lines.append(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},Kinetic,,0,0,0,,{tag}{escape(w['text'])}")
    return header+"\n".join(lines)+"\n"

def qualify(root):
    root=private_root(root);work=Path(tempfile.mkdtemp(prefix="kinetic-",dir=root))
    production=root.parent/"production-v10"/"production-c8mha1bc"
    source=production/"picture.mp4"
    mixed_audio=production/"final.mp4"
    report=json.loads((root/"word-timing-assisted"/"words.json").read_text(encoding="utf-8"))
    # Render the uncaptioned picture with the already mixed audio; do not stack subtitles.
    (work/"kinetic.ass").write_text(subtitles(report["words"],report["duration"]),encoding="utf-8")
    out=work/"final.mp4"
    subprocess.run(["ffmpeg","-v","error","-n","-i",str(source),"-i",str(mixed_audio),"-map","0:v:0","-map","1:a:0","-vf","ass=kinetic.ass","-c:v","libx264","-threads","2","-preset","ultrafast","-c:a","copy",str(out)],cwd=work,check=True,timeout=120)
    meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-show_entries","stream=codec_type,nb_read_frames,width,height,duration","-of","json",str(out)],timeout=35))
    video=next(x for x in meta["streams"] if x["codec_type"]=="video")
    passed=int(video["nb_read_frames"])==450 and (video["width"],video["height"])==(1080,1920)
    result={"passed":passed,"words":len(report["words"]),"frames":int(video["nb_read_frames"]),"sha256":sha(out),"artifact":work.name,"timing_review_required":True,"low_confidence_words":report["low_confidence_words"],"previous_caption_layer_present":False,"publication_authorized":False}
    (work/"receipt.json").write_text(json.dumps(result,indent=2),encoding="utf-8");return result
