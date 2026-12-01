"""Validate private reviewer annotations. Annotations never suppress findings."""
from datetime import date, datetime, timezone
import json
from pathlib import Path, PurePosixPath
import re

RULES = {"potential_secret", "dynamic_execution", "shell_execution", "python_parse_error",
         "privileged_container", "workflow_write_all", "unpinned_workflow_action",
         "suspicious_agent_instruction", "world_writable_file"}
MAX_BYTES = 256 * 1024

def parse_records(payload, today=None):
    today = today or datetime.now(timezone.utc).date()
    if not isinstance(payload, dict) or type(payload.get("schema")) is not int or payload["schema"] != 1 or set(payload) != {"schema", "records"}:
        raise ValueError("Invalid review schema")
    records = payload["records"]
    if not isinstance(records, list) or len(records) > 100:
        raise ValueError("Invalid review count")
    index = {}
    for item in records:
        if not isinstance(item, dict) or set(item) != {"path", "rule", "sha256", "reviewer", "reason", "expires"}:
            raise ValueError("Invalid review record")
        path, rule, digest = item["path"], item["rule"], item["sha256"]
        if not isinstance(path, str) or not 1 <= len(path) <= 512 or "\\" in path or ":" in path or any(ord(c) < 32 for c in path):
            raise ValueError("Invalid relative path")
        p = PurePosixPath(path)
        if p.is_absolute() or ".." in p.parts or p.as_posix() != path or path == ".":
            raise ValueError("Invalid relative path")
        if not isinstance(rule, str) or rule not in RULES or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError("Invalid rule or digest")
        for field, maximum in (("reviewer", 120), ("reason", 1000)):
            value = item[field]
            if not isinstance(value, str) or not value.strip() or len(value) > maximum or any(ord(c) < 32 for c in value):
                raise ValueError("Invalid review attribution")
        expiry = item["expires"]
        if not isinstance(expiry, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", expiry):
            raise ValueError("Invalid review expiry")
        expiry = date.fromisoformat(expiry)
        if not 0 <= (expiry - today).days <= 90:
            raise ValueError("Expired or excessively long review")
        key = (path, rule)
        if key in index:
            raise ValueError("Duplicate review")
        index[key] = digest
    return index

def load_records(path, root):
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError("Invalid review file")
    resolved = path.resolve()
    root = Path(root).resolve()
    if root == resolved or root in resolved.parents:
        raise ValueError("Keep reviewer annotations outside the scanned directory")
    with path.open("rb") as handle:
        raw = handle.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Review file too large")
    return parse_records(json.loads(raw))
