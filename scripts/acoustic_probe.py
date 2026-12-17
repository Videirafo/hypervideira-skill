"""Opt-in acoustic model qualification on a public synthetic Portuguese sample."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time
import urllib.request
from .phoneme_ctc import align

REPO="onnx-community/wav2vec2-lv-60-espeak-cv-ft-ONNX"
REVISION="c69750f5043e5e1f8a71ab95dd3b98338c280c92"
MODEL_SHA="3d1479b5c70836645a4310902479f7f7e8bbc8c16c58745d918804f4f6f9d120"

SOURCE_URLS = {'onnx/model_quantized.onnx': 'https://huggingface.co/onnx-community/wav2vec2-lv-60-espeak-cv-ft-ONNX/resolve/c69750f5043e5e1f8a71ab95dd3b98338c280c92/onnx/model_quantized.onnx', 'vocab.json': 'https://huggingface.co/onnx-community/wav2vec2-lv-60-espeak-cv-ft-ONNX/resolve/c69750f5043e5e1f8a71ab95dd3b98338c280c92/vocab.json'}

def fetch(name,root,limit,expected=None):
    if name not in ("onnx/model_quantized.onnx","vocab.json"):raise ValueError("Unexpected asset")
    target=root/Path(name).name
    h=hashlib.sha256();size=0
    with urllib.request.urlopen(SOURCE_URLS[name],timeout=30) as response,target.open("xb") as f:
        while chunk:=response.read(1024*1024):
            size+=len(chunk)
            if size>limit:raise ValueError("Asset exceeds limit")
            h.update(chunk);f.write(chunk)
    if expected and h.hexdigest()!=expected:raise ValueError("Model checksum mismatch")
    return target

def distance(a,b):
    prev=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        row=[i]
        for j,y in enumerate(b,1):
            row.append(min(row[-1]+1,prev[j]+1,prev[j-1]+(x!=y)))
        prev=row
    return prev[-1]

def greedy_decode(tokens,blank=0):
    result=[];previous=None
    for token in tokens:
        if token!=blank and token!=previous:result.append(token)
        previous=token
    return result

def reference_phones(text):
    import re
    raw=subprocess.check_output(["espeak-ng","-q","-v","pt-br","--ipa=1",text],timeout=10).decode().strip()
    return [p for p in re.split(r"[_\s]+",raw.replace("ˈ","").replace("ˌ","")) if p]

def probe():
    import numpy as np
    import onnxruntime as ort
    with tempfile.TemporaryDirectory(prefix="hv-acoustic-") as t:
        root=Path(t)
        model=fetch("onnx/model_quantized.onnx",root,320_000_000,MODEL_SHA)
        vocab=json.loads(fetch("vocab.json",root,65536).read_text(encoding="utf-8"))
        if len(vocab)!=392 or vocab.get("<pad>")!=0 or set(vocab.values())!=set(range(392)):raise ValueError("Unexpected phoneme vocabulary")
        reverse={v:k for k,v in vocab.items()}
        options=ort.SessionOptions();options.intra_op_num_threads=2;options.inter_op_num_threads=1
        sess=ort.InferenceSession(str(model),sess_options=options,providers=["CPUExecutionProvider"])
        results=[]
        # Fixed test suite, including the original failed word; never drop a failed case.
        for text in ("Olá","vida","casa","bola","tudo","fala"):
            phones=reference_phones(text)
            missing=[p for p in phones if p not in vocab]
            if missing:
                results.append({"text":text,"expected":phones,"unknown_reference_tokens":missing,"quality_pass":False})
                continue
            target=[vocab[p] for p in phones]
            wav=root/"voice.wav"
            subprocess.run(["espeak-ng","-v","pt-br","-s","145","-w",str(wav),text],check=True,timeout=10)
            pcm=subprocess.check_output(["ffmpeg","-v","error","-i",str(wav),"-ar","16000","-ac","1","-f","f32le","-"],timeout=15)
            x=np.frombuffer(pcm,dtype="<f4").copy()
            if not 3200<len(x)<160000:raise ValueError("Unexpected fixture duration")
            x=(x-x.mean())/max(float(x.std()),1e-7)
            inputs={}
            for item in sess.get_inputs():
                if item.name=="input_values":inputs[item.name]=x[None,:]
                elif item.name=="attention_mask":inputs[item.name]=np.ones((1,len(x)),dtype=np.int64)
                else:raise ValueError("Unexpected model input")
            start=time.monotonic()
            logits=sess.run(None,inputs)[0]
            if logits.ndim!=3 or logits.shape[0]!=1 or logits.shape[2]!=392:raise ValueError("Invalid acoustic output")
            raw=logits[0];timing=align(raw,target,0,.02)["phones"]
            greedy=greedy_decode(raw.argmax(1).tolist())
            errors=distance(target,greedy);per=errors/len(target)
            results.append({"text":text,"expected":phones,"recognized":[reverse[t] for t in greedy],"errors":errors,
                "reference_count":len(target),"phone_intervals":timing,"frames":len(raw),"phone_error_rate":round(per,4),
                "elapsed_seconds":round(time.monotonic()-start,3),"quality_pass":per<=.34 and min(p["mean_posterior"] for p in timing)>=.25})
        total=sum(r.get("reference_count",0) for r in results)
        receipt={"inference_executed":bool(total),"model_revision":REVISION,"model_sha256":MODEL_SHA,
            "provider":"CPUExecutionProvider","audio":"generated_espeak_pt_BR","cases":results,
            "weighted_phone_error_rate":round(sum(r.get("errors",0) for r in results)/total,4) if total else None,
            "quality_pass":all(r["quality_pass"] for r in results),"phoneme_boundary_accuracy_verified":False,"publication_authorized":False}
        print("ACOUSTIC_DIAGNOSTICS "+json.dumps(receipt,ensure_ascii=True),flush=True)
        return receipt

if __name__=="__main__":
    probe()
