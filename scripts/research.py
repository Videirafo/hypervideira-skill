"""Review structured research evidence without fetching or executing sources."""
import argparse
import json
from pathlib import Path
import re
from datetime import date
from urllib.parse import urlsplit

LIMIT = 1024 * 1024
TOPICS = ("existing_code", "documentation", "alternatives", "dependencies", "risks")
STRATEGIES = ("reuse", "adapt", "build")

def nonempty(value, limit=2000):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= limit

def read_report(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError("Invalid report file")
    with path.open("rb") as f:
        raw = f.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("Report too large")
    return json.loads(raw)

def source_valid(source):
    if not isinstance(source, dict):
        return False
    if source.get("kind") not in ("local", "official", "external"):
        return False
    if not nonempty(source.get("locator"), 1000) or not nonempty(source.get("finding")):
        return False
    observed = source.get("observed_on")
    try:
        if not isinstance(observed, str) or date.fromisoformat(observed).isoformat() != observed:
            return False
    except ValueError:
        return False
    if source["kind"] != "local":
        try:
            url = urlsplit(source["locator"])
            if url.scheme != "https" or not url.hostname or url.username or url.password or url.query or url.fragment:
                return False
        except ValueError:
            return False
    return True

def assess(report, revision):
    result = {"schema": 1, "decision": "NO-GO", "blockers": [],
              "source_authenticity": "not_verified",
              "network_access": False, "external_actions": "not_authorized"}
    errors = result["blockers"]
    if not isinstance(revision, str) or not re.fullmatch(r"[a-f0-9]{40}", revision):
        errors.append("invalid_expected_revision")
        return result
    if not isinstance(report, dict) or type(report.get("schema")) is not int or report["schema"] != 1:
        errors.append("invalid_schema")
        return result
    if report.get("revision") != revision:
        errors.append("revision_mismatch")
    if not nonempty(report.get("objective")):
        errors.append("missing_objective")
    sources = report.get("sources")
    valid_ids = set()
    if not isinstance(sources, list) or not 1 <= len(sources) <= 30:
        errors.append("invalid_sources")
    else:
        for source in sources:
            sid = source.get("id") if isinstance(source, dict) else None
            if not isinstance(sid, str) or not re.fullmatch(r"s[1-9][0-9]{0,2}", sid) or sid in valid_ids or not source_valid(source):
                errors.append("invalid_or_duplicate_source")
                continue
            valid_ids.add(sid)
    def refs_valid(value):
        return isinstance(value, list) and bool(value) and all(isinstance(x, str) and x in valid_ids for x in value)
    topics = report.get("topics")
    if not isinstance(topics, dict) or set(topics) != set(TOPICS):
        errors.append("topic_set_mismatch")
    else:
        for topic in TOPICS:
            item = topics[topic]
            if not isinstance(item, dict) or item.get("status") not in ("reviewed", "not_applicable") or not nonempty(item.get("rationale")):
                errors.append("unreviewed_topic:" + topic)
                continue
            if item["status"] == "reviewed" and not refs_valid(item.get("sources")):
                errors.append("missing_topic_evidence:" + topic)
            if item["status"] == "not_applicable" and topic in ("alternatives", "risks"):
                errors.append("mandatory_topic_skipped:" + topic)
    options = report.get("options")
    if not isinstance(options, dict) or set(options) != set(STRATEGIES):
        errors.append("option_set_mismatch")
    else:
        for strategy in STRATEGIES:
            option = options[strategy]
            if not isinstance(option, dict) or not nonempty(option.get("tradeoff")) or not refs_valid(option.get("sources")):
                errors.append("incomplete_option:" + strategy)
    if report.get("selected") not in STRATEGIES or not nonempty(report.get("decision_rationale")):
        errors.append("missing_decision")
    unknowns = report.get("unknowns")
    if not isinstance(unknowns, list) or len(unknowns) > 30:
        errors.append("invalid_unknowns")
    else:
        for item in unknowns:
            if not isinstance(item, dict) or type(item.get("blocking")) is not bool or not nonempty(item.get("description")):
                errors.append("invalid_unknown")
            elif item["blocking"]:
                errors.append("blocking_unknown")
    result["valid_source_count"] = len(valid_ids)
    if not errors:
        result["decision"] = "READY_FOR_HUMAN_REVIEW"
    return result

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    args = parser.parse_args(argv)
    try:
        result = assess(read_report(args.report), args.revision)
    except (OSError, ValueError, RecursionError):
        result = {"decision": "NO-GO", "blockers": ["invalid_report_file"]}
    print(json.dumps(result, indent=2))
    return int(result["decision"] != "READY_FOR_HUMAN_REVIEW")
