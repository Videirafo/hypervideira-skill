"""Offline word timestamps from an explicitly installed local Whisper model."""
import argparse
import json
import math
from pathlib import Path
import re
import unicodedata
import wave
import subprocess
from .creative_production import stamp, private_root, sha

def validated(words,duration):
    if not math.isfinite(duration) or duration<=0 or duration>120 or not 1<=len(words)<=800:
        raise ValueError("Invalid timing contract")
    previous=0
    out=[]
    for item in words:
        text=item["text"].strip()
        start,end=float(item["start"]),float(item["end"])
        prob=float(item["probability"])
        if (not text or len(text)>80 or any(ord(c)<32 for c in text) or not all(map(math.isfinite,(start,end,prob))) or not 0<=prob<=1
            or not previous<=start<end<=duration+.02):
            raise ValueError("Invalid or overlapping word timestamps")
        end=min(end,duration)
        if end<=start:raise ValueError("Empty final word")
        out.append({"text":text,"start":round(start,3),"end":round(end,3),"probability":round(prob,4)})
        previous=end
    return out

def normalized_words(text):
    text=unicodedata.normalize("NFC",text).casefold()
    return re.findall(r"[^\W_]+",text,flags=re.UNICODE)

def compare_script(words,expected):
    reference=normalized_words(expected)
    predicted=normalized_words(" ".join(w["text"] for w in words))
    if not reference:raise ValueError("Empty reference")
    previous=list(range(len(predicted)+1))
    for i,a in enumerate(reference,1):
        row=[i]
        for j,b in enumerate(predicted,1):
            row.append(min(row[-1]+1,previous[j]+1,previous[j-1]+(a!=b)))
        previous=row
    errors=previous[-1]
    return {"reference_words":len(reference),"recognized_words":len(predicted),
            "edit_distance":errors,"word_error_rate":round(errors/len(reference),4),
            "text_matches":errors==0,"automatic_release":False}

def alignment(audio,model,output,expected=None,scene_manifest=None):
    from faster_whisper import WhisperModel
    audio=Path(audio).resolve(strict=True);model=Path(model).resolve(strict=True)
    output=private_root(output)
    if not model.is_dir() or not all((model/x).is_file() for x in ("model.bin","config.json","tokenizer.json","vocabulary.txt")):
        raise ValueError("Local model required")
    with wave.open(str(audio),"rb") as stream: duration=stream.getnframes()/stream.getframerate()
    if duration>120 or audio.stat().st_size>30*1024*1024:raise ValueError("Audio exceeds budget")
    engine=WhisperModel(str(model),device="cpu",compute_type="int8",cpu_threads=2,num_workers=1,local_files_only=True)
    import numpy as np
    pcm=subprocess.check_output(["ffmpeg","-v","error","-i",str(audio),"-ac","1","-ar","16000","-f","f32le","-"],timeout=20)
    samples=np.frombuffer(pcm,dtype=np.float32).copy()
    if scene_manifest is None:
        segments,info=engine.transcribe(samples,language="pt",word_timestamps=True,beam_size=3,condition_on_previous_text=False,vad_filter=False)
        words=validated([{"text":w.word,"start":w.start,"end":w.end,"probability":w.probability} for seg in segments for w in (seg.words or [])],duration)
        method="whisper_model_estimate"
    else:
        if not isinstance(scene_manifest,list) or not 1<=len(scene_manifest)<=12:
            raise ValueError("Invalid scene manifest")
        words=[]; references=[]; last=0
        for cue in scene_manifest:
            if set(cue)!={"start","end","text"}:raise ValueError("Invalid scene cue")
            a,b=cue["start"],cue["end"];txt=cue["text"]
            if (type(a) not in (int,float) or type(b) not in (int,float) or
                not math.isfinite(a) or not math.isfinite(b) or not last<=a<b<=duration
                or not isinstance(txt,str) or not 1<=len(txt)<=500):
                raise ValueError("Invalid scene interval or script")
            last=b;references.append(txt)
            chunk=samples[round(a*16000):round(b*16000)]
            segments,info=engine.transcribe(chunk,language="pt",word_timestamps=True,beam_size=5,initial_prompt=txt,condition_on_previous_text=False,vad_filter=False)
            local=validated([{"text":w.word,"start":w.start,"end":w.end,"probability":w.probability} for seg in segments for w in (seg.words or [])],len(chunk)/16000)
            words.extend({**word,"start":a+word["start"],"end":a+word["end"]} for word in local)
        words=validated(words,duration)
        expected=" ".join(references)
        method="script_conditioned_scene_transcription"
    result={"schema":1,"language":info.language,"duration":duration,"words":words,"audio_sha256":sha(audio),"method":method,"review_required":True,
            "low_confidence_words":sum(w["probability"]<.5 for w in words),"automatic_release":False}
    if expected is not None:
        result["script_comparison"]=compare_script(words,expected)
    with (output/"words.json").open("x",encoding="utf-8") as f:json.dump(result,f,ensure_ascii=False,indent=2)
    with (output/"words.srt").open("x",encoding="utf-8") as f:f.write("".join(f"{i+1}\n{stamp(w['start'])} --> {stamp(w['end'])}\n{w['text']}\n\n" for i,w in enumerate(words)))
    return result

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("audio",type=Path);p.add_argument("--model",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--expected",type=Path);p.add_argument("--scene-manifest",type=Path)
    args=p.parse_args(argv)
    print(json.dumps(alignment(args.audio,args.model,args.output,args.expected.read_text(encoding="utf-8") if args.expected else None,json.loads(args.scene_manifest.read_text(encoding="utf-8")) if args.scene_manifest else None),ensure_ascii=False,indent=2))
    return 0

if __name__=="__main__":raise SystemExit(main())
