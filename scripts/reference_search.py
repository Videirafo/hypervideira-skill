import argparse,json
from pathlib import Path
def search(query,category=None):
    data=json.loads((Path(__file__).resolve().parents[1]/'references/catalog.json').read_text())
    return [r for r in data if query.lower() in (r['repo']+' '+(r['description'] or '')).lower() and (not category or category in r['categories'])]
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('query',nargs='?',default='')
    p.add_argument('--category')
    a=p.parse_args()
    print(json.dumps(search(a.query,a.category),ensure_ascii=False,indent=2))
