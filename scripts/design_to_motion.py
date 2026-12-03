"""Offline normalized storyboard compiler and deterministic frame sampler."""
import argparse
import json
import math
import re
from pathlib import Path

PROPS = ("x", "y", "width", "height", "opacity", "rotation")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}")
COLOR = re.compile(r"#[0-9a-fA-F]{6}")
HASH = re.compile(r"[0-9a-f]{64}")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def ident(value):
    require(isinstance(value, str) and ID.fullmatch(value), "invalid identifier")
    return value


def number(value):
    require(type(value) in (int, float) and math.isfinite(value)
            and abs(value) <= 1000000, "invalid numeric value")
    return value


def integer(value, low, high):
    require(type(value) is int and low <= value <= high, "invalid integer")
    return value


def compile_storyboard(source):
    require(isinstance(source, dict) and source.get("version") == 1,
            "unsupported source version")
    fps = integer(source["fps"], 1, 120)
    canvas = {k: integer(source["canvas"][k], 1, 8192)
              for k in ("width", "height")}
    tokens = source.get("tokens", {})
    assets = source.get("assets", {})
    require(isinstance(tokens, dict) and len(tokens) <= 1000, "invalid tokens")
    require(isinstance(assets, dict) and len(assets) <= 1000, "invalid assets")
    for key, color in tokens.items():
        ident(key)
        require(isinstance(color, str) and COLOR.fullmatch(color), "invalid color")
    for key, asset in assets.items():
        ident(key)
        require(isinstance(asset, dict) and isinstance(asset.get("sha256"), str)
                and HASH.fullmatch(asset["sha256"]), "invalid asset digest")
        require(asset.get("kind") in ("svg", "png", "mp4"), "invalid asset kind")
    states = source["states"]
    require(isinstance(states, list) and 2 <= len(states) <= 500, "invalid states")
    normalized = []
    previous = -1
    for state in states:
        frame = integer(state["frame"], 0, 216000)
        require(frame > previous and (previous >= 0 or frame == 0),
                "states must start at zero and increase")
        previous = frame
        layers = state["layers"]
        require(isinstance(layers, list) and len(layers) <= 200, "invalid layers")
        layer_map = {}
        for layer in layers:
            key = ident(layer["id"])
            require(key not in layer_map, "duplicate layer id")
            geometry = {p: number(layer.get(p, 0) if p == "rotation" else layer[p])
                        for p in PROPS}
            require(geometry["width"] > 0 and geometry["height"] > 0
                    and 0 <= geometry["opacity"] <= 1, "invalid geometry")
            asset, token = layer.get("asset"), layer.get("token")
            require((asset is None) != (token is None), "choose one visual identity")
            if asset is not None:
                require(ident(asset) in assets, "unknown asset")
            if token is not None:
                require(ident(token) in tokens, "unknown token")
            layer_map[key] = {"id": key, **geometry, "asset": asset, "token": token}
        normalized.append({"frame": frame, "layers": layer_map})
    return {"version": 1, "fps": fps, "canvas": canvas,
            "tokens": dict(tokens), "assets": {k: {"kind": v["kind"],
            "sha256": v["sha256"]} for k, v in assets.items()},
            "durationFrames": normalized[-1]["frame"] + 1, "states": normalized}


def sample_frame(project, frame):
    """Linear interpolation; crossfade identities; endpoint order is authoritative."""
    integer(frame, 0, project["durationFrames"] - 1)
    states = project["states"]
    for state in states:
        if frame == state["frame"]:
            return list(state["layers"].values())
    for left, right in zip(states, states[1:]):
        if left["frame"] < frame < right["frame"]:
            break
    t = (frame - left["frame"]) / (right["frame"] - left["frame"])
    a, b = left["layers"], right["layers"]
    output = []
    for key in dict.fromkeys([*a, *b]):
        old, new = a.get(key), b.get(key)
        if old is None:
            output.append({**new, "opacity": new["opacity"] * t})
        elif new is None:
            output.append({**old, "opacity": old["opacity"] * (1-t)})
        else:
            g = {p: old[p] + (new[p]-old[p])*t for p in PROPS}
            if (old["asset"], old["token"]) == (new["asset"], new["token"]):
                output.append({**old, **g})
            else:
                output.extend([{**old, **g, "opacity": g["opacity"]*(1-t),
                                "variant": "out"},
                               {**new, **g, "opacity": g["opacity"]*t,
                                "variant": "in"}])
    return output


def motion_psnr(reference, render):
    """PSNR for equal-sized sequences of precomputed motion-energy bytes."""
    require(isinstance(reference, bytes) and isinstance(render, bytes)
            and len(reference) == len(render) and len(reference) > 0,
            "empty or unequal motion samples")
    mse = sum((a-b)**2 for a,b in zip(reference, render)) / len(reference)
    return 99.0 if mse == 0 else 10 * math.log10(255**2 / mse)


def motion_gate(windows, threshold=15):
    require(0 < number(threshold) <= 99, "invalid threshold")
    scores = [motion_psnr(a,b) for a,b in windows]
    require(bool(scores) and all(math.isfinite(x) for x in scores),
            "no valid motion windows")
    return {"windows": len(scores), "min": min(scores),
            "mean": sum(scores)/len(scores), "pass": min(scores) >= threshold}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--frame", type=int)
    args = parser.parse_args()
    try:
        require(args.input.stat().st_size <= 8 * 1024 * 1024, "input too large")
        project = compile_storyboard(json.loads(args.input.read_text(encoding="utf-8")))
        result = project if args.frame is None else sample_frame(project, args.frame)
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
        parser.exit(2, f"invalid storyboard: {exc}\n")


if __name__ == "__main__":
    main()
