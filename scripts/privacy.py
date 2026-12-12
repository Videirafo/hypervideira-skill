"""Conservative public-content checks; never print matched values."""
import argparse
import ipaddress
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

if __package__:
    from .validate import ROOT, REQUIRED, sensitive
    from .guardian import EXTRA_SECRET
else:
    from validate import ROOT, REQUIRED, sensitive
    from guardian import EXTRA_SECRET

EMAIL = re.compile(r"[\w.%+-]+@[\w.-]+\.[A-Za-z]{2,}")
IP = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")
URL = re.compile(r"https?://[^\s<>\x22\x27\x60\)\]]+")
LOCAL = re.compile(r"(?i)(?:/(?:root|opt)/|/(?:home)/[^/\s]+/|[A-Z]:\\Users\\)")
PUBLIC_REPOS = {"videirafo/hypervideira-skill", "garrytan/gstack", "dietrichgebert/ponytail", "affaan-m/ecc", "anthropics/skills"}

PUBLIC_REFERENCE_URLS = {"https://www.skills.sh/", "https://github.com/VoltAgent/awesome-design-md", "https://21st.dev/", "https://motionsites.ai/"}

def inspect(text):
    rules = set()
    if sensitive(text) or EXTRA_SECRET.search(text):
        rules.add("credential_pattern")
    if any(not (m.group().lower().endswith("@users.noreply.github.com") or m.group().lower() == "noreply@github.com") for m in EMAIL.finditer(text)):
        rules.add("email")
    for m in IP.finditer(text):
        try:
            ipaddress.ip_address(m.group())
        except ValueError:
            continue
        rules.add("ipv4")
    if LOCAL.search(text):
        rules.add("local_path")
    for m in URL.finditer(text):
        try:
            raw_url = m.group().rstrip(".,;")
            if raw_url in PUBLIC_REFERENCE_URLS:
                continue
            url = urlsplit(raw_url)
            parts = url.path.strip("/").split("/")
            repo = "/".join(parts[:2]).lower().removesuffix(".git")
            if url.scheme != "https" or url.netloc.lower() != "github.com" or repo not in PUBLIC_REPOS or url.query or url.fragment:
                rules.add("unapproved_url")
        except ValueError:
            rules.add("unapproved_url")
    return rules

def check(root, terms=()):
    findings = []
    for name in sorted(REQUIRED):
        path = root / name
        if path.is_symlink() or not path.is_file():
            findings.append({"file": name, "rules": ["missing_or_unsafe_file"]})
            continue
        try:
            with path.open("rb") as f:
                raw = f.read(2 * 1024 * 1024 + 1)
            if len(raw) > 2 * 1024 * 1024:
                raise ValueError("size")
            text = raw.decode("utf-8")
        except (ValueError, OSError):
            findings.append({"file": name, "rules": ["unreadable_or_oversize"]})
            continue
        rules = inspect(text)
        if any(term.casefold() in (name + "\n" + text).casefold() for term in terms):
            rules.add("private_identifier")
        if rules:
            findings.append({"file": name, "rules": sorted(rules)})
    return findings

def load_terms(path, root):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or root.resolve() in path.resolve().parents:
        raise ValueError("Private list must remain outside the repository")
    with path.open("rb") as f:
        raw = f.read(65537)
    if len(raw) > 65536:
        raise ValueError("Oversize private list")
    terms = [line.strip() for line in raw.decode("utf-8").splitlines() if line.strip()]
    if not terms or len(terms) > 500 or any(len(t) < 3 or len(t) > 256 for t in terms):
        raise ValueError("Invalid private list")
    return terms

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-list", type=Path)
    args = parser.parse_args(argv)
    try:
        terms = load_terms(args.private_list, ROOT) if args.private_list else ()
        findings = check(ROOT, terms)
    except (ValueError, OSError):
        parser.exit(2, "Invalid private list\n")
    print(json.dumps({"decision": "NO-GO" if findings else "NO_SIGNAL", "files_checked": len(REQUIRED), "findings": findings, "private_list_applied": bool(terms)}, indent=2))
    return int(bool(findings))

if __name__ == "__main__":
    raise SystemExit(main())
