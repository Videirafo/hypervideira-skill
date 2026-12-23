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

PUBLIC_REFERENCE_URLS = {"https://www.skills.sh/", "https://github.com/VoltAgent/awesome-design-md", "https://21st.dev/", "https://motionsites.ai/", "https://interney.net/skills-ia/"}

# Exact guide references only; inclusion does not certify upstream or authorize installation.
PUBLIC_REFERENCE_URLS |= {
    "https://developers.google.com/workspace",
    "https://github.com/ChromeDevTools/chrome-devtools-mcp",
    "https://github.com/GoogleChrome/modern-web-guidance",
    "https://github.com/GoogleCloudPlatform/cloud-run-mcp",
    "https://github.com/addyosmani/agent-skills",
    "https://github.com/android/skills",
    "https://github.com/firebase/agent-skills",
    "https://github.com/flutter/agent-plugins",
    "https://github.com/gemini-cli-extensions/conductor",
    "https://github.com/google-gemini/demolab",
    "https://github.com/google-gemini/gemini-skills",
    "https://github.com/google-labs-code/stitch-skills",
    "https://github.com/google/agents-cli",
    "https://github.com/google/elephant-goldfish-model",
    "https://github.com/google/elephant-goldfish-model/blob/main/docs/harnesses.md",
    "https://github.com/google/skills",
    "https://github.com/google/three-live",
    "https://github.com/googleads/google-ads-mcp",
    "https://github.com/googleanalytics/google-analytics-mcp",
    "https://github.com/googleapis/mcp-toolbox",
    "https://github.com/googlemaps/agent-skills",
}

PLUGIN_PUBLIC_URLS = frozenset(('https://agent-plugins.org/schemas/1.0.0/plugin.schema.json', 'https://central.tripangle.com.br/', 'https://central.tripangle.com.br/llms.txt', 'https://chatgpt.com/plugins', 'https://developers.openai.com/plugins/build/plugins', 'https://developers.openai.com/plugins/build/skills', 'https://developers.openai.com/plugins/deploy/submission', 'https://fullcalendar.io/license', 'https://github.com/DietrichGebert/ponytail', 'https://github.com/EL4CTEO/blender-skills', 'https://github.com/Ebony-Vinyl/dsh-our-free-model', 'https://github.com/Ebony-Vinyl/dsh-our-free-model/blob/main/README_EN.md', 'https://github.com/HKUDS/CLI-Anything', 'https://github.com/JDhruv14/line-art-animation', 'https://github.com/Jakeschincariol/instagram-agent-skill', 'https://github.com/OpenMontageInc/OpenMontage', 'https://github.com/RamonSilva20/mapos', 'https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1', 'https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1/blob/main/LICENSE', 'https://github.com/VAST-AI-Research/UniRig', 'https://github.com/VAST-AI-Research/UniRig/blob/main/LICENSE', 'https://github.com/WyattBlue/auto-editor', 'https://github.com/WyattBlue/auto-editor/blob/master/LICENSE', 'https://github.com/achimala/dream-loop', 'https://github.com/ahujasid/mcp-for-blender', 'https://github.com/bcit-ci/CodeIgniter', 'https://github.com/cathrynlavery/diagram-design', 'https://github.com/danielgatis/rembg', 'https://github.com/facebookresearch/demucs', 'https://github.com/freshtechbro/claudedesignskills', 'https://github.com/fullcalendar/fullcalendar', 'https://github.com/garrytan/gstack', 'https://github.com/gauravghongde/social-icons', 'https://github.com/ggml-org/whisper.cpp', 'https://github.com/gitleaks/gitleaks', 'https://github.com/google-ai-edge/mediapipe', 'https://github.com/google-labs-code/stitch-skills', 'https://github.com/hlmitecnologia/vetessence', 'https://github.com/mjmirza/app-store-compliance', 'https://github.com/obra/superpowers', 'https://github.com/praeclarum/sqlite-net', 'https://github.com/remotion-dev/remotion', 'https://github.com/unclebob/crapper', 'https://github.com/unclebob/dryer', 'https://github.com/unclebob/mutator', 'https://github.com/unclebob/ub-mode', 'https://github.com/unclebob/uml-viewer', 'https://support.google.com/youtube/answer/9884579', 'https://www.remotion.dev/docs/license'))

if __package__:
    from .plugin_distribution import ASSET_SHA256, valid_asset
else:
    from plugin_distribution import ASSET_SHA256, valid_asset

def inspect(text, plugin_source=False, reference_source=""):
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
            if raw_url in PUBLIC_REFERENCE_URLS or (plugin_source and raw_url in PLUGIN_PUBLIC_URLS):
                continue
            if reference_source == "references/catalog.json" and re.fullmatch(r"https:" r"//github[.]com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", raw_url):
                continue
            if reference_source == "scripts/reference_sync.py" and raw_url == "https:" "//api.github.com/users/{owner}/{endpoint}?per_page=100&page={page}":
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
        if name in ASSET_SHA256:
            if not valid_asset(path, name):
                findings.append({"file": name, "rules": ["invalid_reviewed_asset"]})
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
        rules = inspect(text, plugin_source=name.startswith("plugins/hypervideiraskill/") or name == "scripts/privacy.py", reference_source=name)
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
