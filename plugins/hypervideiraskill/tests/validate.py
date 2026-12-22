from pathlib import Path
import json,re
import yaml
from PIL import Image
from collections import Counter
root=Path(__file__).resolve().parents[1]
m=json.loads((root/'plugin.json').read_text()); ui=m['extensions']['com.openai']['interface']
assert m['$schema']=='https://agent-plugins.org/schemas/1.0.0/plugin.schema.json'
assert re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',m['name']) and len(m['name'])<=64
assert re.fullmatch(r'\d+\.\d+\.\d+',m['version'])
for k,n in [('displayName',30),('shortDescription',30),('longDescription',4000),('developerName',80)]: assert 0<len(ui[k])<=n,k
assert len(ui['defaultPrompt'])<=3 and all(0<len(x)<=128 for x in ui['defaultPrompt'])
assert len(set(ui['defaultPrompt']))==len(ui['defaultPrompt'])
for key in ['logo','composerIcon']:
 p=root/ui[key]; assert p.is_file() and p.stat().st_size<=5*1024*1024
 with Image.open(p) as im: assert im.width==im.height and 48<=im.width<=4096; im.verify()
skills=list(root.glob('skills/*/SKILL.md')); assert len(skills)==100
for p in skills:
 s=p.read_text(); assert s.startswith('---\n'); fm=yaml.safe_load(s.split('---',2)[1]); assert fm['name']==p.parent.name and 0<len(fm['description'])<=1024
 assert s.split('---',2)[2].strip()
for forbidden in ['mcp.json','.mcp.json','.app.json','hooks','.env']:
 assert not (root/forbidden).exists(),forbidden
for p in root.rglob('*'):
 if p.is_file() and p.suffix in {'.md','.json','.py'} and p.name!='validate.py':
  s=p.read_text(); assert not re.search(r'/' + r'root/|/' + r'opt/obsidian|link_[0-9a-f]{20,}|sk-proj-[A-Za-z0-9_-]{20,}|BEGIN [A-Z ]*PRIVATE KEY',s),str(p)
print('PASS: manifest fields, 100 skill frontmatters, icons, package isolation checks')
translations=m['extensions']['com.openai']['publication']['translations']
assert 0<len(translations['pt-BR']['subtitle'])<=30
assert 0<len(translations['pt-BR']['description'])<=4000
assert len(ui['capabilities'])<=20 and all(0<len(c)<=120 for c in ui['capabilities'])
print('PASS: listing translation and capability limits')
assert len(list(root.glob('skills/yt-*/SKILL.md')))==11
assert all((root/'skills'/n/'SKILL.md').exists() for n in ['yt-viral','yt-script','yt-retention','yt-shorts','yt-package','yt-edit','yt-comment','yt-plan','yt-seo','yt-chapters','yt-audit'])
codex=json.loads((root/'.codex-plugin/plugin.json').read_text()); assert codex['version']==m['version'] and codex['name']==m['name']
refs=(root/'references/external-tools.md').read_text(); assert len(set(re.findall(r'https:' + r'//github.com/[\w.-]+/[\w.-]+',refs)))==33
play=(root/'references/youtube-playbook.md').read_text(); assert len(re.findall(r'^\d+\. ',play,re.M))==21
print('PASS: 11 YouTube skills, 33 unique references, 21 hook formulas and manifest parity')
names={p.parent.name for p in skills}
extra=(root/'references/expansion-3.4.md').read_text()+(root/'references/expansion-3.5.md').read_text()+(root/'references/expansion-3.6.md').read_text()
catalog=re.findall(r'\*\*([a-z0-9-]+)\*\*',(root/'references/catalog.md').read_text()+extra)
assert set(catalog)==names and len(catalog)==len(names)
case_rows=re.findall(r'^\| ([a-z0-9-]+) \|',(root/'references/acceptance-matrix.md').read_text()+extra,re.M)
assert Counter(case_rows)==Counter(names)
assert all(re.search(r'^## Entrega',p.read_text(),re.M) for p in skills)
assert m['version'] in (root/'references/submission-checklist.md').read_text()
print('PASS: exact catalog/matrix coverage and delivery criteria for 100 skills')
assert all('## Protocolo original 3.1' in p.read_text() for p in skills)
assert all((root/q).is_file() for q in ['tools/hypercheck.py','tests/test_hypercheck.py','references/orchestration.md','references/original-methods.md'])
print('PASS: 100 enhanced protocols, original playbooks and offline utility')
