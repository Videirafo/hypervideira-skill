"""Offline interactive preset editor with revision-checked render settings."""
import argparse
import html
import json
from pathlib import Path
from .editorial_bridge import read_json
from .editorial_render import STYLES, render, build_args
from .editorial_review import revision

def settings(job, config):
    if not isinstance(config, dict) or set(config) != {"schema","job_id","style","motion","duration"}:
        raise ValueError("invalid settings fields")
    if type(config["schema"]) is not int or config["schema"] != 1:
        raise ValueError("invalid schema")
    if config["job_id"] != job.get("job_id") or config["job_id"] != revision(job["content"]):
        raise ValueError("settings revision mismatch")
    build_args(job,config["duration"],"font.ttf","preview.mp4",style=config["style"],motion=config["motion"])
    return config

def editor(job):
    config=settings(job,{"schema":1,"job_id":job.get("job_id"),"style":"studio","motion":"static","duration":6})
    c=job["content"]
    payload=json.dumps({"config":config,"styles":STYLES,"width":c["width"],"height":c["height"]},ensure_ascii=True).replace("<","\\u003c")
    title=html.escape(str(c.get("brief","Editorial preview")))
    return """<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline';">
<title>Videira - Editor de estilos</title>
<style>
*{box-sizing:border-box}body{font:16px system-ui;background:#111827;color:#e5e7eb;margin:auto;padding:24px;max-width:1050px}
main{display:grid;grid-template-columns:minmax(240px,1fr) minmax(240px,1.2fr);gap:24px}
section{background:#1e293b;padding:20px;border-radius:14px}label{display:block;margin:14px 0 6px}
select,input,button{width:100%;font:inherit;padding:10px;border-radius:7px}button{margin-top:16px;cursor:pointer}
#preview{position:relative;width:100%;max-width:440px;overflow:hidden;margin:auto;border-radius:8px}
#panel{position:absolute;inset:12% 8%;display:flex;flex-direction:column;align-items:center;text-align:center;justify-content:center;gap:12%;padding:12% 5%;overflow-wrap:anywhere}
#marker{position:absolute;bottom:18%;left:12%;width:4px;height:5%;background:var(--accent)}
.animate #headline{animation:enter .65s both}.animate #sub{animation:enter .65s .45s both}
.animate #marker{animation:travel var(--duration) linear both}
@keyframes enter{from{opacity:0;transform:translateY(24px)}to{opacity:1;transform:none}}@keyframes travel{to{left:85%}}
@media(max-width:680px){main{grid-template-columns:1fr}}
@media(prefers-reduced-motion:reduce){.animate #headline,.animate #sub,.animate #marker{animation:none}}
</style><h1>Editor de estilos</h1><p>Preview aproximado. Render final pelo motor local.</p>
<main><section><label for="style">Estilo</label><select id="style"></select>
<label for="motion">Movimento</label><select id="motion"><option value="static">Estatico</option><option value="layered">Multicamadas</option></select>
<label for="duration">Duracao (2 a 30 segundos)</label><input id="duration" type="number" min="2" max="30" value="6">
<button id="play">Reproduzir previa</button><button id="export">Exportar configuracao JSON</button>
<p id="status" role="status">Nenhuma publicacao autorizada.</p></section>
<section><div id="preview"><div id="panel"><strong id="headline">""" + title + """</strong><span id="sub">Editorial preview</span></div><div id="marker"></div></div></section></main>
<script type="application/json" id="data">""" + payload + """</script><script>
'use strict';
const data=JSON.parse(document.getElementById('data').textContent);
const el=id=>document.getElementById(id);
for(const name of Object.keys(data.styles)){const o=document.createElement('option');o.value=name;o.textContent=name;el('style').append(o);}
function current(){const d=Number(el('duration').value);if(!Number.isInteger(d)||d<2||d>30){throw Error('Duracao invalida');}return {...data.config,style:el('style').value,motion:el('motion').value,duration:d};}
function preview(){try{const c=current(),p=el('preview'),s=data.styles[c.style];p.style.aspectRatio=data.width+'/'+data.height;p.style.backgroundColor='#'+s[0];el('panel').style.backgroundColor='#'+s[1];el('headline').style.color='#'+s[2];el('sub').style.color='#'+s[3];p.style.setProperty('--accent','#'+s[3]);p.style.setProperty('--duration',c.duration+'s');p.classList.remove('animate');void p.offsetWidth;if(c.motion==='layered'){p.classList.add('animate');}el('marker').hidden=c.motion==='static';el('status').textContent='Previa local atualizada.';}catch(e){el('status').textContent=e.message;}}
for(const id of ['style','motion','duration']){el(id).addEventListener('change',preview);}
el('play').addEventListener('click',preview);
el('export').addEventListener('click',()=>{try{const c=current();const url=URL.createObjectURL(new Blob([JSON.stringify(c,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='editorial-settings.json';a.click();URL.revokeObjectURL(url);el('status').textContent='Configuracao exportada.';}catch(e){el('status').textContent=e.message;}});
preview();
</script></html>"""

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    a=sub.add_parser("html");a.add_argument("job");a.add_argument("output")
    a=sub.add_parser("render");a.add_argument("job");a.add_argument("config");a.add_argument("output")
    a.add_argument("--ffmpeg",required=True);a.add_argument("--font",required=True);a.add_argument("--voice")
    a=p.parse_args(argv)
    job=read_json(a.job)
    if a.action=="html":
        with Path(a.output).open("x",encoding="utf-8") as f:
            f.write(editor(job))
        print("EDITOR_CREATED")
    else:
        c=settings(job,read_json(a.config))
        result=render(job,c["duration"],a.ffmpeg,a.font,a.output,a.voice,c["style"],c["motion"])
        result["settings_revision"]=revision(c)
        print(json.dumps(result,indent=2))
    return 0