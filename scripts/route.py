"""Deterministic, advisory routing; no network or external execution."""
import argparse
import json
import unicodedata

RULES = {
    "guardian": ("guardian", "security", "seguranca", "integridade", "governanca"),
    "intelligence": ("memory", "memoria", "decisao", "decision", "aprendizado", "lesson", "contexto"),
    "auditor": ("audit", "auditoria", "auditar", "duplicidade", "inventario"),
    "product": ("product", "produto", "spec", "requisito", "mvp", "campanha", "copywriting", "anuncio", "anuncios"),
    "engineering": ("code", "codigo", "bug", "architecture", "arquitetura", "software", "database", "sql", "postgresql", "supabase"),
    "security": ("security", "seguranca", "auth", "rls", "secret", "senha"),
    "release": ("deploy", "release", "rollback", "publicar", "publicacao"),
    "creative-motion": ("video", "imagem", "animation", "animacao", "prompt", "audiovisual", "remotion", "ffmpeg", "storyboard", "locucao", "documentario", "documentary", "keyframe", "keyframes", "folklore", "folclore", "captions", "legendas", "svg", "geojson", "cartografia", "chibi", "hyperframes", "gsap", "ugc", "whisper", "seedance", "editorial", "character", "personagem", "blender", "rigging", "retargeting", "origami", "kintsugi", "hud", "quaternion", "avatar", "nanquim", "shorts"),
    "automation": ("automation", "automacao", "mcp", "agent", "agente", "telefonia", "omnichannel", "webrtc"),
    "saas": ("saas", "tenant", "crm", "erp", "billing", "assinatura", "assinaturas", "cobranca", "licenciamento"),
    "mobile": ("mobile", "android", "ios", "responsivo", "aplicativo", "aplicativos"),
    "games": ("game", "games", "jogo", "jogos", "gameplay"),
    "ux-ui": ("ux", "ui", "interface", "design", "acessibilidade"),
}

def route(task):
    normalized = "".join(c for c in unicodedata.normalize("NFKD", task.lower()) if not unicodedata.combining(c))
    import re
    words = set(re.findall(r"[a-z0-9]+", normalized))
    selected = {"quality", "security"}
    selected.update(name for name, terms in RULES.items() if words.intersection(terms))
    if "desenho" in words and words.intersection({"animado", "historia", "lenda"}):
        selected.add("creative-motion")
    if "figma" in words and words.intersection({"video", "motion", "animacao", "animation"}):
        selected.add("creative-motion")
    if selected == {"quality", "security"}:
        selected.add("product")
    return sorted(selected)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task")
    args = parser.parse_args()
    print(json.dumps({"modules": route(args.task), "advisory": True}, indent=2))