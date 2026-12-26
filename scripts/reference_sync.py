"""Refresh public reference metadata without fetching or executing repository code."""
import argparse
import json
import os
from pathlib import Path
import re
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {'Videirafo': 'starred', 'Videirafoo': 'starred', 'alagappan567': 'repos'}
CANDIDATE = {'MIT', 'Apache-2.0', 'BSD-2-Clause', 'BSD-3-Clause', 'ISC'}


def collect():
    result = {}
    for owner, endpoint in SOURCES.items():
        seen = set()
        for page in range(1, 1001):
            url = f'https://api.github.com/users/{owner}/{endpoint}?per_page=100&page={page}'
            req = urllib.request.Request(url, headers={'User-Agent': 'HyperVideiraSkill'})
            with urllib.request.urlopen(req, timeout=30) as response:
                rows = json.load(response)
            if not isinstance(rows, list) or len(rows) > 100:
                raise ValueError('Invalid source response')
            for r in rows:
                repo_id = r['id']
                if type(repo_id) is not int or repo_id <= 0 or repo_id in seen:
                    raise ValueError('Invalid or repeated repository id in source')
                seen.add(repo_id)
                description = r.get('description')
                if description is not None:
                    description = re.sub(r'https?://[^\s<>]+', '[external link omitted]', description)
                item = result.setdefault(repo_id, {
                    'id': repo_id, 'repo': r['full_name'], 'url': r['html_url'],
                    'license': (r.get('license') or {}).get('spdx_id'),
                    'language': r.get('language'), 'description': description,
                    'archived': r.get('archived'), 'sources': [],
                })
                item['sources'].append(owner)
            if len(rows) < 100:
                break
        else:
            raise RuntimeError('Pagination limit exceeded')
        if not seen:
            raise RuntimeError(f'Empty source: {owner}')
    return list(result.values())


def by_id(rows):
    if not isinstance(rows, list):
        raise ValueError('Invalid catalog')
    index = {}
    for row in rows:
        if type(row['id']) is not int or row['id'] <= 0 or row['id'] in index:
            raise ValueError('Invalid or duplicate repository id')
        index[row['id']] = row
    return index


def merge(old, new):
    previous = by_id(old)
    by_id(new)
    merged = []
    for item in new:
        r = dict(item)
        prior = previous.get(r['id'], {})
        r['sources'] = sorted(set(r['sources']) | ({'GitMK'} if 'GitMK' in prior.get('sources', []) else set()))
        r['categories'] = prior.get('categories', ['review'])
        r['reuse_status'] = 'candidate-review' if r['license'] in CANDIDATE else 'license-review'
        merged.append(r)
    # GitMK is a reviewed snapshot, not part of the starred API feed.
    seen = {r['id'] for r in merged}
    for item in old:
        if item['id'] not in seen and 'GitMK' in item['sources']:
            r = dict(item)
            r['sources'] = ['GitMK']
            merged.append(r)
    return sorted(merged, key=lambda r: r['repo'].lower())


def refresh(path, *, apply=False, allow_removals=False, fetch=collect):
    original = path.read_bytes()
    old = json.loads(original.decode('utf-8'))
    fetched = fetch()
    if not fetched:
        raise RuntimeError('Empty source snapshot')
    new = merge(old, fetched)
    if not new:
        raise RuntimeError('Empty catalog')
    before, after = by_id(old), by_id(new)
    removed = before.keys() - after.keys()
    added = after.keys() - before.keys()
    changed = sum(before[i] != after[i] for i in before.keys() & after.keys())
    report = {'before': len(old), 'after': len(new), 'added': len(added),
              'removed': len(removed), 'changed': changed, 'apply': apply,
              'blocked': bool(removed and not allow_removals)}
    if apply:
        if report['blocked']:
            raise RuntimeError('Removals detected; review dry run and use --allow-removals explicitly')
        if path.read_bytes() != original:
            raise RuntimeError('Catalog changed during refresh; retry after review')
        if old != new:
            fd, tmp = tempfile.mkstemp(dir=path.parent)
            try:
                with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as f:
                    json.dump(new, f, ensure_ascii=False, indent=2)
                    f.write('\n')
                os.replace(tmp, path)
            finally:
                if os.path.exists(tmp):
                    os.unlink(tmp)
    return report


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--apply', action='store_true')
    p.add_argument('--allow-removals', action='store_true')
    args = p.parse_args()
    print(json.dumps(refresh(ROOT / 'references/catalog.json', apply=args.apply,
                             allow_removals=args.allow_removals)))


if __name__ == '__main__':
    main()
