"""Offline policy filter; no networking, credential access, or execution."""
from decimal import Decimal, InvalidOperation

def _money(value):
    if isinstance(value, bool) or value is None:
        return None
    try:
        n = Decimal(str(value))
        return n if n.is_finite() and n >= 0 else None
    except (InvalidOperation, ValueError, TypeError):
        return None

def eligible_routes(routes, classification, budget, required=(), *, partial=False, side_effect=False):
    """Return names only; all metadata must be verified by an authorized operator."""
    limit = _money(budget)
    if limit is None or partial or side_effect:
        return []
    if classification not in ('public', 'private', 'sensitive'):
        classification = 'sensitive'
    if not isinstance(required, (list, tuple, set, frozenset)) or not all(isinstance(x, str) for x in required):
        return []
    found = []
    for r in routes:
        if not isinstance(r, dict):
            continue
        name = r.get('name')
        cost = _money(r.get('cost'))
        caps = r.get('capabilities', [])
        if not isinstance(name, str) or not name.strip() or cost is None or cost > limit:
            continue
        if not all(r.get(k) is True for k in ('authorized', 'verified', 'healthy')):
            continue
        if not isinstance(caps, (list, tuple, set, frozenset)) or not all(isinstance(x, str) for x in caps) or not set(required).issubset(caps):
            continue
        local = r.get('local_inference') is True
        if classification == 'private' and not (local or r.get('approved_private') is True):
            continue
        if classification == 'sensitive' and not (local or r.get('approved_sensitive') is True):
            continue
        found.append((cost, name))
    return list(dict.fromkeys(name for _, name in sorted(found)))

if __name__ == '__main__':
    print('Offline policy module only. Import eligible_routes; no API calls are made.')
