import argparse
import json
from pathlib import Path


def search(query, category=None, limit=None):
    data = json.loads((Path(__file__).resolve().parents[1] / 'references/catalog.json').read_text(encoding='utf-8'))
    rows = [r for r in data if query.casefold() in (r['repo'] + ' ' + (r['description'] or '')).casefold()
            and (not category or category in r['categories'])]
    return rows if limit is None else rows[:limit]


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('query', nargs='?', default='')
    p.add_argument('--category')
    p.add_argument('--limit', type=int)
    a = p.parse_args()
    if a.limit is not None and not 1 <= a.limit <= 500:
        p.error('--limit must be between 1 and 500')
    # ASCII-safe JSON remains valid even on legacy Windows consoles.
    print(json.dumps(search(a.query, a.category, a.limit), ensure_ascii=True, indent=2))
