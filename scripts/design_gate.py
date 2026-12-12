"""Offline structural check, not visual approval or proof of source consultation."""
import argparse
import re
from pathlib import Path

SOURCES = ("https://www.skills.sh/", "https://github.com/VoltAgent/awesome-design-md", "https://21st.dev/", "https://motionsites.ai/")
SECTIONS = ("Purpose and audience", "References", "Direction and alternatives", "Visual tokens", "Components and states", "Motion and performance", "Anti-generic review", "Evidence and acceptance")

def check(content):
    clean = re.sub(r"<!--.*?-->", "", content, flags=re.S)
    parts = re.split(r"^##[ \t]+(.+?)[ \t]*$", clean, flags=re.M)
    sections = {}
    errors = []
    for title, body in zip(parts[1::2], parts[2::2]):
        if title in sections:
            errors.append("Duplicate section: " + title)
        sections[title] = body.strip()
    for title in SECTIONS:
        if not sections.get(title):
            errors.append("Missing or empty section: " + title)
    refs = sections.get("References", "")
    for url in SOURCES:
        lines = [line for line in refs.splitlines() if url in line]
        if not any(re.search(r"\b\d{4}-\d{2}-\d{2}\b", line) and len(line.replace(url, "").strip()) >= 35 for line in lines):
            errors.append("Reference needs dated adaptation/rights note: " + url)
    return errors

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        errors = check(args.manifest.read_text(encoding="utf-8"))
    except (OSError, UnicodeError) as exc:
        errors = [str(exc)]
    print("\n".join(errors) if errors else "PASS: structure only; independent visual and reference review required.")
    raise SystemExit(bool(errors))
