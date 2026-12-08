"""Bounded offline mono PCM mixer and deterministic original synthesized foley."""
import argparse
from array import array
import hashlib
import json
import math
from pathlib import Path
import random
import sys
import wave

RATE = 48000
EFFECTS = {"cut": .15, "step": .18, "whoosh": .45, "impact": .5,
           "wind": 1.0, "pulse": .3, "chime": .7, "splash": .6, "rustle": .8, "click": .08, "ocean-bed": 5.0, "forest-bed": 5.0, "water-bed": 5.0, "city-bed": 5.0, "room-bed": 5.0, "club-bed": 5.0}
ROLES = {"voice", "music", "ambience"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def integer(value, low, high):
    require(type(value) is int and low <= value <= high, "invalid integer")
    return value


def gain(value):
    require(type(value) in (int, float) and math.isfinite(value) and 0 <= value <= 1,
            "invalid gain")
    return value


def samples(frame, fps):
    return round(frame * RATE / fps)


def pcm(root, relative, limit):
    require(isinstance(relative, str) and bool(relative), "missing WAV")
    rel = Path(relative)
    require(not rel.is_absolute() and not rel.drive and ".." not in rel.parts,
            "unsafe WAV path")
    path = root / rel
    require(path.resolve().is_relative_to(root) and path.is_file()
            and not any((root / Path(*rel.parts[:i])).is_symlink()
                        for i in range(1, len(rel.parts)+1))
            and path.suffix.lower() == ".wav" and path.stat().st_size <= 12*1024*1024,
            "invalid WAV")
    with wave.open(str(path), "rb") as f:
        require(f.getparams()[:3] == (1, 2, RATE) and f.getcomptype() == "NONE",
                "mono PCM16 48 kHz required")
        n = f.getnframes()
        require(0 < n <= limit, "WAV exceeds timeline")
        raw = f.readframes(n)
        require(len(raw) == n * 2, "truncated WAV")
    data = array("h")
    data.frombytes(raw)
    if sys.byteorder != "little":
        data.byteswap()
    return data


def effect(kind, length, seed):
    rng = random.Random(seed)
    low = 0.0
    for i in range(length):
        t = i / RATE
        x = i / max(1, length - 1)
        envelope = min(1.0, x * 35, (1-x)*10)
        low = .92 * low + .08 * rng.uniform(-1, 1)
        if kind == "cut":
            phase = 2 * math.pi * (150*t - 50*t*t/.15)
            y = math.sin(phase) * (1-x)**2
        elif kind == "step":
            y = (.7*math.sin(2*math.pi*85*t) + low) * (1-x)**3
        elif kind == "impact":
            y = (.7*math.sin(2*math.pi*(95*t-45*t*t/.5)) + low) * (1-x)**2
        elif kind == "pulse":
            y = math.sin(2*math.pi*55*t) * (1-x)**2
        elif kind.endswith("-bed"):
            # Original stylized atmospheres, continuous across most of each five-second scene.
            wavelet=.55+.45*math.sin(2*math.pi*.6*t)
            if kind=="ocean-bed":y=low*.65*wavelet
            elif kind=="forest-bed":y=low*.28+.035*math.sin(2*math.pi*1350*t)*max(0,math.sin(2*math.pi*.9*t))**8
            elif kind=="water-bed":y=low*.7+.035*rng.uniform(-1,1)
            elif kind=="city-bed":y=low*.24+.045*math.sin(2*math.pi*83*t)
            elif kind=="room-bed":y=low*.17+.024*math.sin(2*math.pi*110*t)
            else:y=.1*math.sin(2*math.pi*55*t)*(.35+.65*max(0,math.cos(2*math.pi*2*t)))+low*.15
        elif kind == "chime":
            y=(.55*math.sin(2*math.pi*660*t)+.22*math.sin(2*math.pi*990*t))*(1-x)**3
        elif kind == "splash":
            y=(.6*low+.12*rng.uniform(-1,1))*(1-x)**1.4
        elif kind == "rustle":
            y=low*(.55+.45*math.sin(2*math.pi*13*t))*(1-x)
        elif kind == "click":
            y=.7*math.sin(2*math.pi*1300*t)*(1-x)**5
        else:
            y = low * (math.sin(math.pi*x) if kind == "whoosh" else .8)
        yield y * envelope


def mix(plan, source_dir, destination, preview=False):
    require(isinstance(plan, dict), "invalid plan")
    fps = integer(plan.get("fps"), 1, 60)
    frames = integer(plan.get("frames"), 1, fps * 60)
    n = samples(frames, fps)
    channels=plan.get("channels",1)
    require(type(channels) is int and channels in (1,2),"invalid output channels")
    require(type(preview) is bool,"invalid preview flag")
    root = Path(source_dir).resolve(strict=True)
    target = Path(destination)
    require(root.is_dir() and target.parent.is_dir() and target.suffix.lower() == ".wav"
            and not target.exists() and not target.is_symlink(), "new WAV destination required")
    tracks = plan.get("tracks", [])
    events = plan.get("events", [])
    require(isinstance(tracks, list) and len(tracks) <= 12
            and isinstance(events, list) and len(events) <= 120, "audio budget exceeded")
    require(bool(tracks or events), "empty mix")
    voice = array("f", [0]) * n
    bed = array("f", [0]) * n
    right = array("f", [0]) * n if channels==2 else None
    def pan(value):
        require(type(value) in (int,float) and math.isfinite(value) and -1<=value<=1,"invalid pan")
        return math.cos((value+1)*math.pi/4),math.sin((value+1)*math.pi/4)
    intervals = []
    for track in tracks:
        require(isinstance(track, dict) and track.get("role") in ROLES
                and track.get("rights_ok") is True, "invalid or unlicensed track")
        start = samples(integer(track.get("start"), 0, frames-1), fps)
        data = pcm(root, track.get("path"), n-start)
        level = gain(track.get("gain", .8))
        role = track["role"]
        if role == "voice":
            require(track.get("language") == "pt-BR" and (track.get("listening_approved") is True or preview),
                    "PT-BR listening review required")
            require(not any(start < b and start+len(data) > a for a,b in intervals),
                    "overlapping voice tracks")
            intervals.append((start, start+len(data)))
        bus = voice if role == "voice" else bed
        left_gain,right_gain=pan(track.get("pan",0))
        require(role!="voice" or track.get("pan",0)==0,"voice must be centered")
        for i, value in enumerate(data):
            val=value/32768*level
            if right is not None and role!="voice":
                bed[start+i]+=val*left_gain;right[start+i]+=val*right_gain
            else:bus[start+i]+=val
    seen = set()
    for event in events:
        require(isinstance(event, dict) and isinstance(event.get("kind"), str)
                and event["kind"] in EFFECTS, "unknown effect")
        kind = event["kind"]
        frame = integer(event.get("frame"), 0, frames-1)
        require((kind, frame) not in seen, "duplicate effect at frame")
        seen.add((kind, frame))
        start = samples(frame, fps)
        length = round(EFFECTS[kind]*RATE)
        require(start+length <= n, "effect exceeds timeline")
        level = gain(event.get("gain", .18))
        left_gain,right_gain=pan(event.get("pan",0))
        for i, value in enumerate(effect(kind, length, frame)):
            bed[start+i] += value*level*(left_gain if right is not None else 1)
            if right is not None:right[start+i]+=value*level*right_gain
    # Smooth ducking based on the actual narration amplitude, with 30 ms attack/200 ms release.
    envelope = 0.0
    duck = 1.0
    peak = 0.0
    for i in range(n):
        envelope = max(abs(voice[i]), envelope * .9995)
        desired = .28 if envelope > .025 else 1.0
        duck += (desired-duck) / (1440 if desired < duck else 9600)
        bed[i] = voice[i] + bed[i] * duck
        peak = max(peak, abs(bed[i]))
        if right is not None:
            right[i]=voice[i]+right[i]*duck
            peak=max(peak,abs(right[i]))
    require(peak > 0, "silent mix")
    scale = min(1.0, .89/peak)
    data = array("h", (round(x*scale*32767) for x in bed)) if right is None else array("h",(round(x*scale*32767) for pair in zip(bed,right) for x in pair))
    if sys.byteorder != "little":
        data.byteswap()
    raw = data.tobytes()
    with target.open("xb") as handle:
        with wave.open(handle, "wb") as f:
            f.setparams((channels,2,RATE,0,"NONE","not compressed"))
            f.writeframes(raw)
    with target.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    return {"samples":n,"sample_rate":RATE,"duration_seconds":n/RATE,
            "peak":peak*scale,"channels":channels,"preview_only":preview,"sha256":digest,"voice_tracks":len(intervals),
            "effects":len(events),"listening_verified_by_tool":False,
            "tts_generated":False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        require(args.plan.stat().st_size <= 128*1024, "plan too large")
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
        print(json.dumps(mix(plan, args.plan.parent, args.output), indent=2))
    except (OSError, ValueError, TypeError, wave.Error, EOFError):
        parser.exit(2, "Audio mix rejected\n")


if __name__ == "__main__":
    main()
