"""V40: bounded native 3D two-actor proof, real local speech, digest-bound QA."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import wave
from .creative_editing_v30 import speak, VOICES
from .creative_editing_v20 import music
from .sound_design import mix
from .webgl_preview import render_frames
from .media_quality import audit
from .editorial_render import execute
from .design_to_motion import require

FPS=12
W,H=1080,1920
def sha(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def foley_events():
    # Authored cues on the speaker-change and gesture beats; not motion capture.
    return [dict(kind="chime",frame=0,gain=.12,pan=-.3),
            dict(kind="whoosh",frame=32,gain=.12,pan=.3),
            dict(kind="click",frame=36,gain=.15,pan=.3)]
def import_audio_plan(data,fps=12):
    """Convert preview editor seconds to frame-based review-only manifest.
    Media bytes, verified rights and digests must be attached separately.
    """
    require(isinstance(data,dict) and data.get("schema")=="audio-editor-preview/1","invalid audio editor contract")
    tracks=data.get("tracks")
    require(isinstance(tracks,list) and 0<len(tracks)<=12,"invalid track count")
    out=[]
    for i,t in enumerate(tracks):
        require(isinstance(t,dict) and t.get("role") in ("voice","music","ambience","sfx"),"invalid role")
        name=t.get("name")
        require(isinstance(name,str) and name and len(name)<=255 and "/" not in name and chr(92) not in name and name not in (".",".."),"invalid media name")
        start,duration,gain=(t.get(k) for k in ("startSeconds","durationSeconds","gain"))
        require(all(type(v) in (float,int) for v in (start,duration,gain)) and 0<=start<60 and 0<duration<=60 and 0<=gain<=1,"invalid track")
        a=round(start*fps);b=min(60*fps,a+round(duration*fps))
        require(a<b,"empty track")
        out.append(dict(id=f"track-{i}",name=name,start=a,end=b,gain=gain,role=t["role"],rights="pending",sha256=None))
    return dict(schema="creative-audio-review/1",fps=fps,tracks=out,renderable=False)
def job_manifest(engine_sha,inputs,worker):
    """Portable handoff, no automatic remote dispatch."""
    require(isinstance(engine_sha,str) and len(engine_sha)==40 and all(c in "0123456789abcdef" for c in engine_sha),"invalid engine revision")
    require(worker in ("windows","macbook","s24","vps","kaggle"),"unknown worker")
    require(isinstance(inputs,dict) and inputs and all(isinstance(k,str) and isinstance(v,str) and len(v)==64 and all(c in "0123456789abcdef" for c in v) for k,v in inputs.items()),"invalid input digests")
    return dict(schema="compute-lab-creative-job/1",engine_sha=engine_sha,inputs=inputs,worker=worker,width=W,height=H,fps=FPS,frames=72,cost_ceiling_cents=0,dispatch=False,remote_verified=False)
def produce(package,out,sandbox_user,preview_size=False):
    out=Path(out).absolute()
    require(not out.exists() and out.parent.is_dir(),"new output directory required")
    ff=shutil.which("ffmpeg");require(ff,"FFmpeg required")
    width,height=(360,640) if preview_size else (W,H)
    with tempfile.TemporaryDirectory(dir=out.parent) as folder:
        stage=Path(folder)
        tracks,timing,envelopes=speak(stage)
        # First two measured utterances; render 3s for each, no fabricated phonemes.
        require(timing[0]["end"]<=36 and timing[1]["end"]<=96,"utterance exceeds 3-second shot")
        segments=[]
        for i,(speaker,start) in enumerate((("ana",0),("leo",60))):
            seg=stage/f"shot-{i}"
            evidence=render_frames(package,seg,width,height,FPS,3,sandbox_user=sandbox_user,stage_variant="dual-v40",start_frame=start,mouth=envelopes[speaker][start:start+36])
            segments.append(evidence)
        tracks=[dict(tracks[0]),dict(tracks[1],start=36)]
        music(stage/"music.wav",6)
        tracks.append(dict(role="music",path="music.wav",start=0,gain=.5,rights_ok=True))
        mixed=mix(dict(fps=FPS,frames=72,tracks=tracks,events=foley_events(),channels=2),stage,stage/"mix.wav",preview=True)
        frames=stage/"sequence";frames.mkdir()
        for i in range(2):
            for j in range(36):shutil.copyfile(stage/f"shot-{i}"/f"{j:06d}.png",frames/f"{i*36+j:06d}.png")
        target=stage/"video.mp4"
        execute([ff,"-nostdin","-v","error","-framerate",str(FPS),"-i",str(frames/"%06d.png"),"-i",str(stage/"mix.wav"),"-map","0:v:0","-map","1:a:0","-c:v","libx264","-preset","veryfast","-threads","2","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-movflags","+faststart",str(target)])
        qa=audit(target,dict(width=width,height=height,fps=FPS,frames=72,audio=True,motion=True))
        require(qa["technical_pass"] and qa["media"]["audio_channels"]==2,"QA failed")
        result=dict(schema=1,quality=qa,segments=segments,mix=mixed,voices=VOICES,source_audio_sha256=[sha(stage/f"voice-{i}.wav") for i in range(2)],speech_engine="espeak-ng fallback",phonemes_aligned=False,actors=2,native_full_hd=not preview_size,compute_lab_verified=False,artistic_review=False,publication_authorized=False)
        (stage/"report.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
        out.mkdir()
        for f in ("video.mp4","mix.wav","report.json"):shutil.copyfile(stage/f,out/f)
        shutil.copyfile(frames/"000018.png",out/"frame-a.png")
        shutil.copyfile(frames/"000054.png",out/"frame-b.png")
    return result
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("package",type=Path);a.add_argument("output",type=Path);a.add_argument("--sandbox-user",required=True);a.add_argument("--preview-size",action="store_true");x=a.parse_args()
    r=produce(x.package,x.output,x.sandbox_user,x.preview_size)
    print(json.dumps({k:v for k,v in r.items() if k!="segments"},ensure_ascii=False))