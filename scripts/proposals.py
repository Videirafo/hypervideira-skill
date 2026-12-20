"""Compare one untrusted action with a separate operator-selected local scope."""
import json

MAX_PROPOSAL = 256


def _fields(pairs):
    if len(pairs) != 1 or pairs[0][0] != "action":
        raise ValueError("Expected one action")
    return dict(pairs)


def matches(scope, proposal):
    """The caller must allowlist the trusted scope before matching."""
    if not isinstance(scope, str) or not scope or not isinstance(proposal, str):
        return False
    if len(proposal) > MAX_PROPOSAL:
        return False
    try:
        data = json.loads(proposal, object_pairs_hook=_fields)
    except ValueError:
        return False
    return isinstance(data, dict) and data.get("action") == scope
