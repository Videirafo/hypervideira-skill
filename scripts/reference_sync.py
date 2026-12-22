import argparse,json,urllib.request,os,tempfile,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SOURCES={'Videirafo':'starred','Videirafoo':'starred','alagappan567':'repos'}
def collect():
    result={}
    for owner,endpoint in SOURCES.items():
        for page in range(1,1001):
            url=f'https://api.github.com/users/{owner}/{endpoint}?per_page=100&page={page}'
            req=urllib.request.Request(url,headers={'User-Agent':'HyperVideiraSkill'})
            with urllib.request.urlopen(req,timeout=30) as response:
                rows=json.load(response)
            for r in rows:
                x=result.setdefault(r['id'],{'id':r['id'],'repo':r['full_name'],'url':r['html_url'],'license':(r.get('license') or {}).get('spdx_id'),'language':r.get('language'),'description':re.sub(r'https?://[^\s<>]+','[external link omitted]',r.get('description') or ''),'archived':r.get('archived'),'sources':[]})
                x['sources'].append(owner)
            if len(rows)<100: break
        else: raise RuntimeError('Pagination limit exceeded')
    return list(result.values())
def merge(old,new):
    previous={r['repo'].lower():r for r in old}
    for r in new:
        prior=previous.get(r['repo'].lower(),{})
        r['categories']=prior.get('categories',['review'])
        r['reuse_status']='candidate-review' if r['license'] in ('MIT','Apache-2.0','BSD-2-Clause','BSD-3-Clause','ISC') else 'license-review'
    return sorted(new,key=lambda r:r['repo'].lower())
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--apply',action='store_true')
    args=p.parse_args()
    path=ROOT/'references/catalog.json'
    old=json.loads(path.read_text())
    new=merge(old,collect())
    if not new: raise RuntimeError('Empty catalog')
    print(json.dumps({'before':len(old),'after':len(new),'added':len({r['repo'].lower() for r in new}-{r['repo'].lower() for r in old}),'apply':args.apply}))
    if args.apply:
        fd,tmp=tempfile.mkstemp(dir=path.parent)
        try:
            with os.fdopen(fd,'w') as f: json.dump(new,f,ensure_ascii=False,indent=2)
            os.replace(tmp,path)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)
if __name__=='__main__': main()
