"""Private, offline media inventory and contact sheets; never executes source files."""
import argparse
import hashlib
import html
import json
from pathlib import Path
import unicodedata
from urllib.parse import quote

VIDEO = {".mp4", ".mov", ".mkv", ".webm", ".avi"}
AUDIO = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"}
IMAGE = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}
MAX_BYTES = 512 * 1024 * 1024

def classify(path):
    suffix = Path(path).suffix.lower()
    return next((kind for kind, exts in (("video", VIDEO), ("audio", AUDIO),
                 ("image", IMAGE)) if suffix in exts), "document")

def normalized(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text.lower())
                   if not unicodedata.combining(c))

def identity(path):
    return hashlib.sha256(path.encode("utf-8")).hexdigest()[:24]

def scan(root):
    for path in sorted(root.rglob("*")):
        if path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root):
            if any(x.is_symlink() for x in path.parents if x != root and x.is_relative_to(root)):
                continue
            yield path

def sheet(frames, destination):
    from PIL import Image, ImageDraw
    canvas = Image.new("RGB", (780, 660), "#17202b")
    draw = ImageDraw.Draw(canvas)
    for i, (time, img) in enumerate(frames):
        x, y = (i % 3) * 260, (i // 3) * 330
        img.thumbnail((244, 302))
        canvas.paste(img, (x + (260-img.width)//2, y + 6))
        draw.text((x + 8, y + 310), f"{time:.3f}s", fill="white")
    canvas.save(destination, quality=85)

def inspect_media(path, kind, preview):
    if kind == "image":
        from PIL import Image, ImageOps
        with Image.open(path) as im:
            im = ImageOps.exif_transpose(im)
            result = {"width": im.width, "height": im.height}
            im.thumbnail((520, 520))
            im.convert("RGB").save(preview, quality=85)
        return result
    import av
    with av.open(str(path), mode="r") as media:
        duration = float(media.duration / av.time_base) if media.duration else None
        result = {"seconds": duration, "streams": []}
        for stream in media.streams:
            if stream.type not in {"video", "audio"}:
                continue
            c = stream.codec_context
            item = {"type": stream.type, "codec": c.name}
            if stream.type == "video":
                item.update(width=c.width, height=c.height,
                            fps=float(stream.average_rate) if stream.average_rate else None)
            else:
                item.update(sampleRate=c.sample_rate, channels=c.channels)
            result["streams"].append(item)
        if kind == "video":
            stream = media.streams.video[0]
            if not duration or not stream.time_base or duration > 1800:
                raise ValueError("unsupported duration")
            stream.thread_type = "SLICE"
            stream.codec_context.thread_count = 2
            origin = stream.start_time or 0
            frames = []
            for fraction in (.05, .22, .40, .58, .76, .94):
                target = duration * fraction
                media.seek(origin + int(target / float(stream.time_base)), stream=stream,
                           backward=True, any_frame=False)
                chosen = None
                for n, frame in enumerate(media.decode(stream)):
                    if frame.pts is None:
                        continue
                    t = float((frame.pts-origin) * stream.time_base)
                    if t >= target or n >= 600:
                        chosen = (t, frame.to_image())
                        break
                if chosen:
                    frames.append(chosen)
            if len(frames) != 6:
                raise ValueError("incomplete frame sampling")
            sheet(frames, preview)
            result["sampleTimes"] = [round(t, 3) for t, _ in frames]
        return result

def html_page(rows, output, source_root):
    import os
    cards = []
    for row in rows:
        path = row["path"]
        label = html.escape(path)
        link = html.escape(quote(os.path.relpath(source_root / path, output).replace("\\", "/")))
        search = html.escape(normalized(path + " " + row["kind"]), quote=True)
        preview = row.get("preview")
        img = f'<img loading="lazy" src="{html.escape(preview)}" alt="Amostra">' if preview else ""
        details = html.escape(json.dumps(row.get("metadata", {}), ensure_ascii=False))
        cards.append(f'<article data-search="{search}" data-kind="{row["kind"]}">{img}'
                     f'<h3>{label}</h3><p>{row["kind"]} | {row["status"]}</p>'
                     f'<details><summary>Metadados</summary><pre>{details}</pre></details>'
                     f'<a href="{link}">Abrir original</a></article>')
    return """<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Creative Motion | Acervo local</title><style>
body{font:16px system-ui;background:#111827;color:#f1f5f9;padding:20px;margin:auto;max-width:1400px}
header{position:sticky;top:0;background:#111827;padding:12px 0;z-index:1}
input,select{font:inherit;padding:10px;margin:4px;background:#243244;color:white;border:1px solid #64748b;border-radius:8px}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));gap:16px}
article{background:#1e293b;border-radius:12px;padding:14px;overflow:hidden}
img{width:100%;height:auto}h3{font-size:15px;overflow-wrap:anywhere}pre{white-space:pre-wrap;overflow-wrap:anywhere}
a{color:#93c5fd}article[hidden]{display:none}
</style><header><h1>Creative Motion — biblioteca privada</h1>
<p>Amostras técnicas; revisão artística e direitos ainda exigem confirmação.</p>
<input id="q" placeholder="Buscar arquivo ou pasta" aria-label="Busca">
<select id="kind" aria-label="Tipo"><option value="">Todos</option><option>video</option>
<option>audio</option><option>image</option><option>document</option></select><span id="n"></span>
</header><main>""" + "".join(cards) + """</main><script>
const q=document.getElementById('q'),k=document.getElementById('kind'),n=document.getElementById('n');
function filter(){let c=0;const s=q.value.toLowerCase().normalize('NFKD').replace(/\\p{M}/gu,'');
for(const a of document.querySelectorAll('article')){a.hidden=!(a.dataset.search.includes(s)&&(!k.value||a.dataset.kind===k.value));if(!a.hidden)c++}n.textContent=c+' arquivos'}
q.addEventListener('input',filter);k.addEventListener('change',filter);filter();
</script></html>"""

def build(source, output):
    root, output = Path(source).resolve(strict=True), Path(output).resolve()
    if not root.is_dir() or output.is_relative_to(root) or root.is_relative_to(output):
        raise ValueError("source and output must be separate")
    output.mkdir(exist_ok=False, parents=True)
    (output/"previews").mkdir()
    rows = []
    for path in scan(root):
        rel = path.relative_to(root).as_posix()
        kind = classify(rel)
        row = {"id": identity(rel), "path": rel, "kind": kind,
               "bytes": path.stat().st_size, "status": "inventoried",
               "editorialReview": "pending", "rights": "unverified"}
        try:
            if row["bytes"] > MAX_BYTES:
                raise ValueError("file exceeds size cap")
            with path.open("rb") as f:
                row["sha256"] = hashlib.file_digest(f, "sha256").hexdigest()
            if kind != "document":
                preview = "previews/" + row["id"] + ".jpg"
                row["metadata"] = inspect_media(path, kind, output/preview)
                if (output/preview).is_file():
                    row["preview"] = preview
                row["status"] = "sampled" if kind != "audio" else "metadata"
        except Exception as exc:
            row["status"], row["error"] = "error", type(exc).__name__
        rows.append(row)
    summary = {"files": len(rows), "bytes": sum(r["bytes"] for r in rows),
               "types": {k: sum(r["kind"] == k for r in rows) for k in ("video","audio","image","document")},
               "errors": sum(r["status"] == "error" for r in rows),
               "previews": sum("preview" in r for r in rows)}
    (output/"catalog.json").write_text(json.dumps({"summary": summary, "assets": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    (output/"index.html").write_text(html_page(rows, output, root), encoding="utf-8")
    return summary

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.source, args.output), ensure_ascii=False))

if __name__ == "__main__":
    main()
