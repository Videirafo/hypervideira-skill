"""V9 character performance: authored poses and bounded PCM amplitude envelope."""
import array
import math
import sys
import wave
from .design_to_motion import require, integer

EMOTIONS=("neutral","happy","sad","surprised","concerned","focused")
POSES=("rest","explain","wave","walk","point","welcome","think","shrug")
DEFAULT=dict(emotion="neutral",pose="rest",mouth=0.0)


def validate_performance(track,worlds,frames):
    require(isinstance(track,list) and len(track)<=200,"invalid performance track")
    out=[];last=0
    for cue in track:
        require(isinstance(cue,dict) and set(cue)=={"start","end","emotion","pose"},"invalid performance cue")
        start=integer(cue["start"],last,frames-1)
        end=integer(cue["end"],start+1,frames)
        require(cue["emotion"] in EMOTIONS and cue["pose"] in POSES,"unknown performance preset")
        require(any(w["start"]<=start<end<=w["end"] and w["character"]!="none" for w in worlds),
                "performance must fit a scene with a character")
        out.append(dict(cue));last=end
    return out


def amplitude_wav(path,fps,frames):
    """RMS per video frame, mono/stereo PCM16; not phoneme recognition."""
    integer(fps,1,120);integer(frames,1,1800)
    with wave.open(str(path),"rb") as f:
        channels=f.getnchannels();rate=f.getframerate()
        require(channels in (1,2) and f.getsampwidth()==2 and rate in (22050,24000,44100,48000)
                and f.getcomptype()=="NONE" and 0<f.getnframes()<=rate*120,"unsupported WAV")
        out=[];prev=0.0;total=f.getnframes()
        for i in range(frames):
            start=min(total,i*rate//fps);end=min(total,(i+1)*rate//fps)
            f.setpos(start);raw=f.readframes(end-start)
            require(len(raw)==(end-start)*channels*2,"truncated WAV")
            samples=array.array("h");samples.frombytes(raw)
            if sys.byteorder!="little":samples.byteswap()
            rms=math.sqrt(sum(x*x for x in samples)/len(samples))/32768 if samples else 0
            target=max(0,min(1,(rms-.012)/.16))
            prev=0.0 if target==0 else .7*target+.3*prev
            out.append(round(prev,4))
        return out


# Explicitly authored/imported IPA symbols; no speech recognition or forced alignment.
PHONEMES={"a":"A","ɐ":"A","ɛ":"E","e":"E","i":"E","ɔ":"O","o":"O","u":"U",
          "m":"M","p":"M","b":"M","f":"F","v":"F","t":"E","d":"E","s":"E","z":"E",
          "ʃ":"U","ʒ":"U","k":"A","ɡ":"A","n":"E","ɲ":"E","l":"E","ɾ":"E","ʁ":"A",
          "sil":"closed"}

def validate_phonemes(track,performances,frames):
    require(isinstance(track,list) and len(track)<=3000,"invalid phoneme track")
    result=[];last=0
    for cue in track:
        require(isinstance(cue,dict) and set(cue)=={"start","end","phoneme"},"invalid phoneme cue")
        start=integer(cue["start"],last,frames-1);end=integer(cue["end"],start+1,frames)
        phoneme=cue["phoneme"]
        require(isinstance(phoneme,str) and phoneme in PHONEMES,"unsupported phoneme")
        require(any(p["start"]<=start<end<=p["end"] for p in performances),"phoneme outside performance")
        result.append((start,end,PHONEMES[phoneme]));last=end
    return result

def sample_performance(track,frame,envelope=(),visemes=()):
    cue=next((c for c in track if c["start"]<=frame<c["end"]),None)
    if cue is None:return None
    result=dict(emotion=cue["emotion"],pose=cue["pose"],mouth=envelope[frame] if frame<len(envelope) else 0.0)
    if visemes:result["viseme"]=next((v for a,b,v in visemes if a<=frame<b),"closed")
    return result


def arm_pose(pose,side,swing):
    """Shoulder stays anchored; returns elbow and wrist in rig coordinates."""
    if pose=="welcome":return side*42,-86,side*64,-98+swing*.15
    if pose=="shrug":return side*37,-83,side*52,-111+swing*.1
    if pose=="think" and side==1:return 35,-82,13,-124
    if pose=="point" and side==1:return 44,-98,72,-105+swing*.1
    if pose in ("explain","wave") and side==1:return 36,-86-swing*.3,53,-105-swing
    if pose=="walk":return side*37,-82,side*44+side*swing*.3,-58
    return side*37,-82,side*44,-58
