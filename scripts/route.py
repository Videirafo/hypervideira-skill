"""Deterministic, advisory routing; no network or external execution."""
import argparse
import json
import unicodedata

RULES = {
    "learning-expansion": ("ugc", "cartoon", "faceless", "viseme", "visema", "lipsync"),
    "premium-low-ticket": ("ebook", "ebooks", "lowticket", "apostila", "apostilas", "workbook", "workbooks"),
    "prompt-intelligence": ("prompt", "prompts", "prompting"),
    "guardian": ("guardian", "security", "seguranca", "integridade", "governanca"),
    "intelligence": ("memory", "memoria", "decisao", "decision", "aprendizado", "lesson", "contexto"),
    "auditor": ("audit", "auditoria", "auditar", "duplicidade", "inventario"),
    "product": ("product", "produto", "spec", "requisito", "mvp"),
    "engineering": ("code", "codigo", "bug", "architecture", "arquitetura", "software", "database", "sql", "postgresql", "supabase"),
    "security": ("security", "seguranca", "auth", "rls", "secret", "senha"),
    "release": ("deploy", "release", "rollback", "publicar", "publicacao"),
    "creative-motion": ("video", "imagem", "animation", "animacao", "prompt", "audiovisual", "remotion", "ffmpeg", "storyboard", "locucao", "documentario", "documentary", "keyframe", "keyframes", "folklore", "folclore", "captions", "legendas"),
    "automation": ("automation", "automacao", "mcp", "agent", "agente"),
    "saas": ("saas", "tenant", "crm", "erp", "billing"),
    "mobile": ("mobile", "android", "ios", "responsivo", "aplicativo", "aplicativos"),
    "games": ("game", "games", "jogo", "jogos", "gameplay"),
    "ux-ui": ("ux", "ui", "interface", "interfaces", "design", "redesign", "acessibilidade", "site", "sites", "website", "websites", "pagina", "paginas", "dashboard", "dashboards", "landing", "frontend", "hud", "app", "apps", "aplicativo", "aplicativos"),
}

def route(task):
    normalized = "".join(c for c in unicodedata.normalize("NFKD", task.lower()) if not unicodedata.combining(c))
    import re
    words = set(re.findall(r"[a-z0-9]+", normalized))
    selected = {"quality", "security"}
    selected.update(name for name, terms in RULES.items() if words.intersection(terms))
    if any(pair <= words for pair in ({"paper", "cut"}, {"recorte", "papel"}, {"sem", "rosto"}, {"hook", "video"}, {"skill", "adapter"}, {"documentos", "seguranca"})):
        selected.add("learning-expansion")
    if {"low", "ticket"} <= words or {"produto", "digital"} <= words or {"digital", "product"} <= words:
        selected.add("premium-low-ticket")
    if selected == {"quality", "security"}:
        selected.add("product")
    return sorted(selected)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task")
    args = parser.parse_args()
    print(json.dumps({"modules": route(args.task), "advisory": True}, indent=2))
