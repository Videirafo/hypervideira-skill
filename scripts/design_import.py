"""Restricted, offline design import. Unsupported visuals fail rather than flatten."""
import argparse
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from .design_to_motion import compile_storyboard, ident, number, integer, require, COLOR

SVG_NS = "http://www.w3.org/2000/svg"
LIMIT = 2 * 1024 * 1024


def read_local(path):
    with path.open("rb") as handle:
        data = handle.read(LIMIT + 1)
    require(len(data) <= LIMIT, "source too large")
    return data


def token_for(identity):
    return "paint:" + hashlib.sha256(identity.encode("utf-8")).hexdigest()


def bind(tokens, identity, color):
    require(isinstance(color, str) and COLOR.fullmatch(color), "unsupported fill")
    key = token_for(identity)
    color = color.upper()
    require(tokens.get(key, color) == color, "token color conflict; resolve modes first")
    tokens[key] = color
    return key


def unit(value):
    value = number(value)
    require(0 <= value <= 1, "invalid unit interval")
    return value


def svg_num(value):
    require(isinstance(value, str) and re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)", value),
            "SVG requires plain numeric coordinates")
    return number(float(value))


def rectangle(key, x, y, width, height, opacity, token, canvas):
    require(width > 0 and height > 0 and x >= 0 and y >= 0
            and x + width <= canvas["width"] and y + height <= canvas["height"],
            "rectangle outside canvas or invalid size")
    return dict(id=ident(key), x=x, y=y, width=width, height=height,
                opacity=unit(opacity), token=token)


def svg_state(raw, mapping, tokens):
    require(len(raw) <= LIMIT, "source too large")
    text = raw.decode("utf-8")
    require(not re.search(r"<!|<\?", text.lstrip("\ufeff").removeprefix(
        '<?xml version="1.0" encoding="UTF-8"?>'), re.I), "XML directives forbidden")
    root = ET.fromstring(text)
    prefix = "{" + SVG_NS + "}" if root.tag == "{" + SVG_NS + "}svg" else ""
    require(root.tag == prefix + "svg", "invalid SVG root")
    require(set(root.attrib) <= {"width", "height", "viewBox", "version"},
            "unsupported SVG root attributes")
    width, height = (svg_num(root.attrib[k]) for k in ("width", "height"))
    require(width.is_integer() and height.is_integer(), "integer canvas required")
    canvas = dict(width=integer(int(width), 1, 8192), height=integer(int(height), 1, 8192))
    if "viewBox" in root.attrib:
        require([svg_num(v) for v in root.attrib["viewBox"].split()] ==
                [0, 0, width, height], "unsupported viewBox")
    layers, seen = [], set()

    def visit(node, depth):
        require(depth <= 16 and not (node.text or "").strip()
                and not (node.tail or "").strip(), "unsupported SVG content")
        if node.tag == prefix + "g":
            require(set(node.attrib) <= {"id"}, "unsupported group styling")
            for child in node:
                visit(child, depth + 1)
            return
        require(node.tag == prefix + "rect" and len(node) == 0, "unsupported SVG element")
        a = node.attrib
        require(set(a) <= {"id", "x", "y", "width", "height", "fill", "opacity",
                          "fill-opacity", "data-token"}, "unsupported SVG attributes")
        original = ident(a["id"])
        require(original not in seen, "duplicate SVG id")
        seen.add(original)
        key = ident(mapping.get(original, original))
        fill = a.get("fill", "#000000")
        identity = "svg-style:" + ident(a["data-token"]) if "data-token" in a else "svg-layer:" + key + ":" + fill.upper()
        layers.append(rectangle(key, svg_num(a.get("x", "0")), svg_num(a.get("y", "0")),
                     svg_num(a["width"]), svg_num(a["height"]),
                     unit(svg_num(a.get("opacity", "1"))) * unit(svg_num(a.get("fill-opacity", "1"))),
                     bind(tokens, identity, fill), canvas))
        require(len(layers) <= 200, "too many layers")

    require(not (root.text or "").strip(), "unexpected SVG text")
    for child in root:
        visit(child, 0)
    require(set(mapping) <= seen, "unknown SVG mapping ID")
    return canvas, layers


def figma_state(data, frame_id, mapping, tokens):
    """Selected FRAME from a locally saved REST nodes response."""
    frame = data["nodes"][frame_id]["document"]
    require(frame["type"] == "FRAME" and frame["id"] == frame_id, "invalid selected frame")
    require(frame.get("visible", True) is True and frame.get("opacity", 1) == 1
            and frame.get("rotation", 0) == 0 and not frame.get("effects")
            and not frame.get("strokes") and not frame.get("isMask")
            and not frame.get("cornerRadius") and not any(frame.get("rectangleCornerRadii", []))
            and frame.get("blendMode", "PASS_THROUGH") in ("PASS_THROUGH", "NORMAL"),
            "unsupported frame styling")
    transform = frame["relativeTransform"]
    require(len(transform) == 2 and all(len(row) == 3 for row in transform)
            and [transform[0][:2], transform[1][:2]] == [[1, 0], [0, 1]],
            "unsupported frame transform")
    box = frame["absoluteBoundingBox"]
    ox, oy = number(box["x"]), number(box["y"])
    w, h = number(box["width"]), number(box["height"])
    require(w == int(w) and h == int(h), "integer canvas required")
    canvas = dict(width=integer(int(w), 1, 8192), height=integer(int(h), 1, 8192))
    layers, seen = [], set()

    def paint(node, key):
        fills = [p for p in node.get("fills", []) if p.get("visible", True)]
        require(len(fills) == 1 and fills[0]["type"] == "SOLID", "one solid fill required")
        p = fills[0]
        c = p["color"]
        color = "#" + "".join(format(round(unit(c[k]) * 255), "02X") for k in "rgb")
        aliases = node.get("boundVariables", {}).get("fills", [])
        alias = p.get("boundVariables", {}).get("color")
        if aliases:
            require(len(aliases) == 1, "ambiguous fill binding")
            require(alias is None or alias == aliases[0], "conflicting variable bindings")
            alias = aliases[0]
        style = node.get("styles", {}).get("fill")
        if alias is not None:
            require(alias["type"] == "VARIABLE_ALIAS", "unsupported variable binding")
            identity = "figma-variable:" + alias["id"]
        elif style:
            identity = "figma-style:" + style
        else:
            identity = "figma-layer:" + key + ":" + color
        return bind(tokens, identity, color), unit(p.get("opacity", 1)) * unit(c.get("a", 1))

    if any(p.get("visible", True) for p in frame.get("fills", [])):
        token, opacity = paint(frame, "canvas-background")
        layers.append(rectangle("canvas-background", 0, 0, w, h, opacity, token, canvas))
    children = frame["children"]
    require(isinstance(children, list) and len(children) <= 200, "invalid children")
    for node in children:
        original = ident(node["id"])
        require(original not in seen, "duplicate Figma ID")
        seen.add(original)
        if node.get("visible", True) is False:
            continue
        require(node["type"] == "RECTANGLE" and not node.get("children")
                and not node.get("effects") and not node.get("strokes") and not node.get("isMask")
                and not node.get("cornerRadius") and not any(node.get("rectangleCornerRadii", []))
                and node.get("rotation", 0) == 0 and node.get("blendMode", "NORMAL") == "NORMAL",
                "unsupported Figma visual")
        # Geometry export is required to detect rotations and scaling reliably.
        transform = node["relativeTransform"]
        require(len(transform) == 2 and all(len(row) == 3 for row in transform)
                and [transform[0][:2], transform[1][:2]] == [[1, 0], [0, 1]],
                "unsupported rectangle transform")
        key = ident(mapping.get(original, original))
        require(key != "canvas-background", "reserved layer ID")
        b = node["absoluteBoundingBox"]
        token, opacity = paint(node, key)
        layers.append(rectangle(key, number(b["x"])-ox, number(b["y"])-oy,
                     number(b["width"]), number(b["height"]),
                     opacity * unit(node.get("opacity", 1)), token, canvas))
    require(set(mapping) <= seen, "unknown Figma mapping ID")
    return canvas, layers


def import_storyboard(manifest, directory):
    require(manifest.get("version") == 1, "invalid manifest")
    states = manifest["states"]
    require(isinstance(states, list) and 2 <= len(states) <= 50, "invalid state count")
    directory = directory.resolve()
    tokens, output, provenance = {}, [], []
    canvas = None
    for state in states:
        filename = state["file"]
        require(isinstance(filename, str) and re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,127}", filename),
                "only local sibling source files are allowed")
        path = directory / filename
        require(not path.is_symlink() and path.is_file(), "unsafe source file")
        raw = read_local(path)
        mapping = state.get("mapping", {})
        require(isinstance(mapping, dict) and len(mapping) <= 200, "invalid mapping")
        for k, v in mapping.items():
            ident(k)
            ident(v)
        kind = state["kind"]
        if kind == "svg" and path.suffix.lower() == ".svg":
            current, layers = svg_state(raw, mapping, tokens)
        elif kind == "figma" and path.suffix.lower() == ".json":
            current, layers = figma_state(json.loads(raw), ident(state["node"]), mapping, tokens)
        else:
            raise ValueError("unsupported source kind")
        require(canvas is None or canvas == current, "canvas mismatch")
        canvas = current
        output.append(dict(frame=state["frame"], layers=layers))
        provenance.append(dict(frame=state["frame"], kind=kind,
                               sha256=hashlib.sha256(raw).hexdigest()))
    source = dict(version=1, fps=manifest["fps"], canvas=canvas, tokens=tokens, states=output)
    compile_storyboard(source)
    return {"storyboard": source, "provenance": provenance}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--storyboard-only", action="store_true")
    args = parser.parse_args()
    try:
        result = import_storyboard(json.loads(read_local(args.manifest)), args.manifest.parent)
        print(json.dumps(result["storyboard"] if args.storyboard_only else result,
                         allow_nan=False, indent=2))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError,
            RecursionError, ET.ParseError) as exc:
        parser.exit(2, "design import rejected: " + type(exc).__name__ + "\n")


if __name__ == "__main__":
    main()
