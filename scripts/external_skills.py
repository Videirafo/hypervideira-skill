"""Seleção consultiva de skills externas, sem instalar ou executar arquivos de terceiros."""
from __future__ import annotations

import argparse
import json
import re
import unicodedata
from pathlib import Path

SOURCE = "https://interney.net/skills-ia/"
SKILLS = {
    "criar-prompts": {"version": "2.1", "words": ("prompt", "prompts", "pacref", "instrucoes de sistema"), "module": "intelligence"},
    "apresentacoes-pptx": {"version": "1.10", "words": ("powerpoint", "pptx", "slides", "apresentacao", "apresentacoes"), "module": "product"},
    "criar-imagens": {"version": "1.2", "words": ("imagem", "imagens", "retrato", "restaurar foto", "fotografia", "foto"), "module": "creative-motion"},
    "otimizar-seo-geo": {"version": "1.2", "words": ("seo", "geo", "ranqueamento", "indexacao", "busca generativa"), "module": "product"},
    "resolver-problemas": {"version": "3.1", "words": ("diagnostico", "resolver problema", "problema travado", "avaliar decisao", "decidir"), "module": "engineering"},
}
GUIDE = {"id": "guia-anti-ia-padroes-llm", "kind": "reference-only", "words": ("anti ia", "anti-ia", "humanizar texto", "cacoetes", "naturalidade do texto", "padroes de llm")}

def normalize(value: str) -> str:
    value = "".join(c for c in unicodedata.normalize("NFKD", value.casefold()) if not unicodedata.combining(c))
    return " ".join(re.findall(r"[a-z0-9]+", value))

def includes(text: str, trigger: str) -> bool:
    return f" {normalize(trigger)} " in f" {text} "

def select(task: str) -> dict:
    normalized = normalize(task)
    selected = [name for name, spec in SKILLS.items() if any(includes(normalized, term) for term in spec["words"])]
    guide = any(includes(normalized, term) for term in GUIDE["words"])
    return {
        "skills": selected,
        "guide": GUIDE["id"] if guide else None,
        "advisory": True,
        "auto_install": False,
        "source": SOURCE,
    }

def inventory(base: Path) -> dict:
    """Somente metadados: não ler ou executar scripts externos."""
    checked = {}
    for name, spec in SKILLS.items():
        candidates = [base / "interney" / name / "SKILL.md", base / name / "SKILL.md"]
        found = next((p for p in candidates if p.is_file()), None)
        checked[name] = {"version_declared": spec["version"], "present": found is not None}
    guide = [base / "interney" / "ANTI_IA.md", base / "interney" / "guias" / "ANTI_IA.md", base / "ANTI_IA.md"]
    return {"skills": checked, "guide_present": any(p.is_file() for p in guide)}

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", nargs="?", default="")
    parser.add_argument("--inventory-root", type=Path)
    args = parser.parse_args()
    data = select(args.task)
    if args.inventory_root is not None:
        data["inventory"] = inventory(args.inventory_root)
    print(json.dumps(data, indent=2, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
