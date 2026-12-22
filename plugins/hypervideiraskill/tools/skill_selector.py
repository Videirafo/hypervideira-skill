"""Bounded, deterministic advisory selector. No external execution."""
import argparse
import json
from pathlib import Path
import re
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
ALIASES = {
    "tenant-isolation-testing": ("isolamento multi tenant", "isolamento multi-tenant", "cross tenant", "tenant isolation", "rls"),
    "agent-handoff-contract": ("handoff", "transferencia de agente", "troca de agente"),
    "capability-negotiation": ("negociacao de capacidades", "capability negotiation"),
    "knowledge-curation": ("curadoria de conhecimento", "curadoria de memoria", "knowledge curation"),
    "event-reconciliation": ("reconciliacao de eventos", "conciliacao financeira", "event reconciliation"),
    "asset-rights-ledger": ("direitos de ativos", "asset rights", "licenca de imagem"),
    "motion-continuity": ("continuidade de cenas", "continuidade visual", "motion continuity"),
    "game-economy-balance": ("economia de jogos", "game economy", "balanceamento de recompensas"),
    "design-token-governance": ("design tokens", "tokens de design"),
    "public-release-sanitization": ("publicacao segura", "repositorio publico", "public release", "sanitizacao"),
    "restore-drill": ("restauracao de backup", "restore drill"),
    "incident-response": ("incidente de producao", "incident response"),
    "workflow-reliability": ("webhook idempotente", "automacao n8n"),
    "mobile-game": ("jogo mobile", "mobile game"),
    "avatar-lipsync": ("lip sync", "sincronizacao labial"),
    "design-critique": ("design generico", "auditoria visual"),
    "skill-radar": ("novas skills", "descobrir habilidades"),
}
# Profiles describe review paths, not confirmed native loader behavior.
AGENT_PROFILES = {
    "chatgpt": ("plugin", None),
    "codex": ("project-preview", "AGENTS.md"),
    "claude-code": ("project-preview", "CLAUDE.md"),
    "copilot": ("project-preview", ".github/copilot-instructions.md"),
    "cursor": ("project-preview", ".cursor/rules/hypervideira.mdc"),
    "opencode": ("project-preview", "AGENTS.md"),
    "gemini-cli": ("project-preview", "GEMINI.md"),
    "hermes": ("manual-reference", None),
    "openclaw": ("manual-reference", None),
    "pi": ("manual-reference", None),
}
AGENT_ALIASES = {"claude": "claude-code", "copilot-cli": "copilot", "gemini": "gemini-cli"}

def agent_profile(agent):
    canonical = AGENT_ALIASES.get(agent, agent)
    if canonical not in AGENT_PROFILES:
        raise ValueError("Unknown agent")
    mode, path = AGENT_PROFILES[canonical]
    return {"agent": canonical, "candidate_mode": mode, "suggested_path": path,
            "native_loader_verified": False, "runtime_verified": False,
            "security_verified": False, "ready_for_execution": False,
            "decision": "REVIEW_ONLY"}

def compatibility_matrix(root=ROOT):
    entries = catalog(root)
    manifest = json.loads((root / "plugin.json").read_text(encoding="utf-8"))
    return {"schema": 1, "version": manifest["version"], "skills": len(entries),
            "agents": [agent_profile(name) for name in AGENT_PROFILES],
            "automatic_execution": False, "network_access": False,
            "authorization_granted": False}

STOP = frozenset("a o as os de da do das dos e em para por com um uma the of and to for in use criar crie fazer faca quero".split())

def normalize(text):
    text = "".join(c for c in unicodedata.normalize("NFKD", text.casefold()) if not unicodedata.combining(c))
    return " ".join(re.findall(r"[a-z0-9]+", text))

def words(text):
    return set(normalize(text).split()) - STOP

def catalog(root=ROOT):
    entries = {}
    for path in sorted((root / "skills").glob("*/SKILL.md")):
        if path.is_symlink() or path.parent.is_symlink():
            raise ValueError("Unsafe catalog path")
        content = path.read_text(encoding="utf-8")
        match = re.match(r"^---\nname: ([a-z0-9-]+)\ndescription: ([^\n]+)\n---\n", content)
        if not match or match[1] != path.parent.name or match[1] in entries:
            raise ValueError("Invalid skill")
        entries[match[1]] = match[2].strip('"')
    if not entries:
        raise ValueError("Empty catalog")
    return entries

def select(query=None, skill=None, limit=3, root=ROOT, agent=None):
    if type(limit) is not int or not 1 <= limit <= 3 or bool(query is not None) == bool(skill is not None):
        raise ValueError("Specify exactly one selector; limit 1-3")
    entries = catalog(root)
    manifest = json.loads((root / "plugin.json").read_text(encoding="utf-8"))
    candidates = []
    if skill is not None:
        if skill not in entries:
            raise ValueError("Unknown skill")
        candidates = [(100, skill, "explicit")]
    else:
        if not isinstance(query, str) or not 1 <= len(query.strip()) <= 500:
            raise ValueError("Invalid query")
        normalized = normalize(query)
        tokens = words(query)
        for name, description in entries.items():
            explicit = " " + normalize(name) + " " in " " + normalized + " "
            matched = any(" " + normalize(alias) + " " in " " + normalized + " " for alias in ALIASES.get(name, ()))
            overlap = len(tokens & words(name + " " + description))
            score = 50 if explicit else 30 if matched else overlap
            if score >= 2:
                candidates.append((score, name, "name" if explicit else "alias" if matched else "lexical"))
    candidates.sort(key=lambda row: (-row[0], row[1]))
    strong = [row for row in candidates if row[0] >= 30]
    chosen = (strong if strong else candidates)[:limit]
    result = {"schema": 1, "version": manifest["version"], "decision": "SUGGESTIONS" if chosen else "NEEDS_REVIEW",
            "skills": [{"name": name, "path": "skills/" + name + "/SKILL.md", "basis": basis, "score": score} for score, name, basis in chosen],
            "automatic_execution": False, "network_access": False, "authorization_granted": False}
    if agent is not None:
        result["agent_profile"] = agent_profile(agent)
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--query")
    group.add_argument("--skill")
    group.add_argument("--matrix", action="store_true")
    parser.add_argument("--agent", choices=(*AGENT_PROFILES, *AGENT_ALIASES))
    parser.add_argument("--limit", type=int, default=3)
    args = parser.parse_args()
    if args.matrix and args.agent is not None:
        parser.error("--matrix lists all agents")
    try:
        result = compatibility_matrix() if args.matrix else select(args.query, args.skill, args.limit, agent=args.agent)
    except (OSError, ValueError, KeyError):
        parser.exit(2, "Invalid selection or catalog\n")
    print(json.dumps(result, ensure_ascii=True, indent=2))

if __name__ == "__main__":
    main()
