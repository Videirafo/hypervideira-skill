"""Build a private original 3D narrative preview from a digest-bound PT-BR WAV."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from .design_to_motion import require
from .design_performance import amplitude_wav
from .design_av import check_wav
from .webgl_preview import render_frames
from .sound_design import mix
from .media_quality import audit

def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def produce(package,voice,expected_sha,output,sandbox_user=None,environment="studio",rights_reviewed=False):
    require(rights_reviewed is True,"operator voice rights review required")
    voice=Path(voice).absolute();out=Path(output).absolute()
    require(check_wav(voice)==6 and sha(voice)==expected_sha,"six-second reviewed-source WAV digest required")
    require(not out.exists() and out.parent.is_dir(),"new output required")
    ffmpeg=shutil.which("ffmpeg");require(ffmpeg,"ffmpeg required")
    fps=12;width,height=540,960
    envelope=amplitude_wav(voice,fps,72)
    with tempfile.TemporaryDirectory(dir=out.parent) as folder:
        stage=Path(folder);shutil.copyfile(voice,stage/"voice.wav")
        require(sha(stage/"voice.wav")==expected_sha,"voice copy mismatch")
        report=render_frames(package,stage/"frames",width,height,fps,6,environment,sandbox_user=sandbox_user,mouth=envelope)
        mix_report=mix({"fps":fps,"frames":72,"channels":2,"tracks":[{"role":"voice","path":"voice.wav","start":0,"gain":.65,"rights_ok":True,"language":"pt-BR","listening_approved":False}],"events":[{"kind":"chime","frame":0,"gain":.18,"pan":-.4},{"kind":"room-bed","frame":0,"gain":.32,"pan":.15},{"kind":"whoosh","frame":61,"gain":.22,"pan":.5}]},stage,stage/"mix.wav",preview=True)
        target=stage/"video.mp4"
        subprocess.run([ffmpeg,"-nostdin","-v","error","-framerate",str(fps),"-i",str(stage/"frames"/"%06d.png"),"-i",str(stage/"mix.wav"),"-map","0:v:0","-map","1:a:0","-c:v","libx264","-threads","2","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-t","6","-movflags","+faststart",str(target)],check=True,capture_output=True,timeout=60)
        qa=audit(target,dict(width=width,height=height,fps=fps,frames=72,audio=True,motion=True))
        require(qa["technical_pass"] and qa["media"]["audio_channels"]==2,"3D preview failed technical QA")
        result={"schema":1,"webgl":report,"audio":mix_report,"quality":qa,"voice_sha256":expected_sha,"voice_motion":"amplitude_not_phonemes","preview_only":True,"publication_authorized":False}
        (stage/"report.json").write_text(json.dumps(result,indent=2))
        out.mkdir()
        for f in ("video.mp4","mix.wav","report.json"):shutil.copyfile(stage/f,out/f)
        shutil.copyfile(stage/"frames"/"000024.png",out/"frame.png")
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("package",type=Path);p.add_argument("voice",type=Path);p.add_argument("sha256");p.add_argument("output",type=Path);p.add_argument("--sandbox-user");p.add_argument("--environment",default="studio",choices=["studio","forest","city"])
    p.add_argument("--voice-rights-reviewed",action="store_true");a=p.parse_args();r=produce(a.package,a.voice,a.sha256,a.output,a.sandbox_user,a.environment,a.voice_rights_reviewed)
    print(json.dumps({k:v for k,v in r.items() if k!="webgl"}))
if __name__=="__main__":main()
