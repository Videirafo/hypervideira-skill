"""Offline checks for the intended public repository surface."""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
MODULES = ("product", "engineering", "security", "quality", "release", "creative-motion", "automation", "saas", "mobile", "games", "ux-ui", "auditor", "orchestrator", "intelligence", "guardian")
REQUIRED = {"README.md", "README.pt-BR.md", "AGENTS.md", "SKILL.md", "LICENSE", "SECURITY.md", "CONTRIBUTING.md", "CODE_OF_CONDUCT.md", "REFERENCES.md", "CHANGELOG.md", "VERSION", ".gitignore", ".github/workflows/validate.yml", "scripts/validate.py", "tests/test_validate.py", "examples/example.md", "templates/spec.md", "templates/review.md", "templates/release.md", "templates/creative-brief.md"} | {f"skills/{m}/SKILL.md" for m in MODULES}
REQUIRED |= {"docs/clients.md", "docs/quality-gates.md", "scripts/route.py", "scripts/quality_gate.py", "tests/test_v11.py", "templates/qa-report.json", "templates/prompts.md", "examples/qa-example.json"}
REQUIRED |= {"scripts/audit.py", "tests/test_audit.py", "docs/auditor.md"}
REQUIRED |= {"scripts/orchestrate.py", "tests/test_orchestrate.py", "docs/orchestrator.md", "templates/workflow-state.json"}
REQUIRED |= {"scripts/intelligence.py", "tests/test_intelligence.py", "docs/intelligence.md"}
REQUIRED |= {"hypervideira.py", "tests/test_cli.py", "docs/consolidation.md"}
REQUIRED |= {"scripts/release_check.py", "tests/test_release_check.py", "docs/release-readiness.md"}
REQUIRED |= {"scripts/guardian.py", "tests/test_guardian.py", "docs/guardian.md"}
REQUIRED |= {"templates/release-evidence.json"}
REQUIRED |= {"scripts/finding_review.py", "tests/test_finding_review.py", "templates/finding-review.json"}
REQUIRED |= {"scripts/privacy.py", "tests/test_privacy.py"}
REQUIRED |= {"scripts/harness.py", "tests/test_harness.py", "docs/harness.md"}
REQUIRED |= {"scripts/adapters.py", "tests/test_adapters.py"}
REQUIRED |= {"scripts/checkpoints.py", "tests/test_checkpoints.py", "docs/checkpoints.md"}
REQUIRED |= {"scripts/research.py", "tests/test_research.py", "templates/research-report.json", "docs/research.md"}
REQUIRED |= {"scripts/learning.py", "tests/test_learning.py", "docs/learning.md"}
REQUIRED |= {"scripts/skill_factory.py", "tests/test_skill_factory.py", "templates/skill-spec.json", "docs/factory.md"}
REQUIRED |= {"scripts/recovery.py", "tests/test_recovery.py", "templates/handoff.json", "docs/recovery.md"}
REQUIRED |= {"scripts/council.py", "tests/test_council.py", "templates/council-report.json", "docs/council.md"}
REQUIRED |= {"scripts/performance.py", "tests/test_performance.py", "docs/performance.md"}
REQUIRED |= {"scripts/catalog.py", "tests/test_catalog.py", "docs/catalog.md"}
REQUIRED |= {"tests/test_integrated_workflow.py", "docs/qualification.md"}
REQUIRED |= {"docs/v3.md", "tests/test_release_docs.py"}
REQUIRED |= {"docs/fitness.md", "tests/test_routing_fitness.py"}
REQUIRED |= {"skills/design-to-motion/SKILL.md", "scripts/design_to_motion.py", "tests/test_design_to_motion.py"}
REQUIRED |= {"scripts/design_import.py", "tests/test_design_import.py"}
REQUIRED |= {"scripts/design_editor.js", "scripts/design_editor_ui.js", "examples/design-editor.html", "tests/test_design_editor.js"}
REQUIRED |= {"scripts/design_render.py", "tests/test_design_render.py"}
REQUIRED |= {"scripts/design_av.py", "tests/test_design_av.py"}
REQUIRED |= {"scripts/design_world.py", "tests/test_design_world.py"}
REQUIRED |= {"scripts/design_director.py", "tests/test_design_director.py"}
REQUIRED |= {"scripts/design_performance.py", "tests/test_design_performance.py"}
REQUIRED |= {"scripts/design_sprite.py", "tests/test_design_sprite.py"}
REQUIRED |= {"docs/editorial-motion.md", "scripts/editorial_plan.py", "tests/test_editorial_plan.py"}
REQUIRED |= {"scripts/editorial_render.py", "tests/test_editorial_render.py"}
REQUIRED |= {"scripts/media_library.py", "tests/test_media_library.py"}
REQUIRED |= {"scripts/editorial_captions.py", "tests/test_editorial_captions.py"}
REQUIRED |= {"docs/competency-expansion.md", "scripts/competence.py", "tests/test_competence.py"}
REQUIRED |= {"docs/historical-svg-shorts.md"}
REQUIRED |= {"docs/video-engine-selection.md", "scripts/video_engine.py", "tests/test_video_engine.py"}
REQUIRED |= {"docs/sound-design.md", "scripts/sound_design.py", "tests/test_sound_design.py"}
REQUIRED |= {"docs/character-engine.md", "scripts/character_engine.py", "tests/test_character_engine.py"}
REQUIRED |= {"docs/world-engine-pro.md", "scripts/world_engine_pro.py", "tests/test_world_engine_pro.py"}
REQUIRED |= {"docs/cinematic-camera.md", "scripts/cinematic_camera.py", "tests/test_cinematic_camera.py"}
REQUIRED |= {"docs/physics-engine.md", "scripts/physics_engine.py", "tests/test_physics_engine.py"}
REQUIRED |= {"docs/neural-voice.md", "scripts/neural_voice.py", "tests/test_neural_voice.py"}
REQUIRED |= {"docs/hybrid-render.md", "scripts/hybrid_render.py", "tests/test_hybrid_render.py"}
REQUIRED |= {"docs/media-quality.md", "scripts/media_quality.py", "tests/test_media_quality.py"}
REQUIRED |= {"docs/creative-studio.md", "scripts/creative_studio.py", "tests/test_creative_studio.py", "examples/creative-studio.html"}
REQUIRED |= {"docs/creative-studio-p21-p30.md", "tests/test_creative_studio_generation2.py"}
REQUIRED |= {"scripts/portable_rig.py", "tests/test_portable_rig.py"}
REQUIRED |= {"docs/creative-studio-p32-p40.md", "scripts/rig_ik.py", "scripts/three_import_check.mjs", "tests/test_studio_generation3.py", "examples/scene-editor.html"}
REQUIRED |= {"scripts/studio_3d.mjs", "scripts/webgl_preview.py", "scripts/export_organic_glb.mjs", "scripts/blender_import_rig.py", "tests/test_webgl_preview.py", "docs/creative-studio-p41-p50.md", "examples/multitrack-editor.html", "scripts/narrated_3d_preview.py"}
REQUIRED |= {"scripts/blender_preview_rig.py"}
REQUIRED |= {"scripts/webgl_assembly.py", "scripts/check_organic_glb.mjs"}
REQUIRED |= {"scripts/character_profile.py", "scripts/studio_story.py", "tests/test_studio_story.py", "docs/creative-studio-p51-p60.md", "examples/character-creator.html"}
REQUIRED |= {"examples/studio-workspace.html"}
REQUIRED |= {"scripts/studio_3d_pro.mjs", "scripts/studio_projects.py", "scripts/studio_live.py", "examples/studio-live.html", "tests/test_studio_projects.py", "docs/creative-studio-p61-p100.md"}
REQUIRED |= {"scripts/studio_templates.py"}
REQUIRED |= {"scripts/check_studio_pro.mjs"}
REQUIRED |= {"scripts/studio_styles.py", "tests/test_studio_styles.py", "docs/studio-style-consolidation.md"}
PATTERNS = (
    re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----"),
    re.compile(r"(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|sk-[A-Za-z0-9_-]{24,}|AKIA[A-Z0-9]{16})"),
    re.compile(r"(?i)(?:password|api[_-]?key|access[_-]?token|client[_-]?secret)\s*[:=]\s*[\"'][^\"'\s]{12,}[\"']"),
)

def sensitive(text):
    return any(pattern.search(text) for pattern in PATTERNS)

def validate(root):
    errors = []
    for path in sorted(REQUIRED):
        if not (root / path).is_file():
            errors.append(f"Missing: {path}")
    for p in root.rglob("*"):
        rel = p.relative_to(root)
        if rel.parts[0] == ".git":
            continue
        if p.is_symlink():
            errors.append(f"Symlink: {rel}")
            continue
        if "__pycache__" in rel.parts and p.is_file() and p.suffix == ".pyc":
            continue
        if not p.is_file():
            continue
        if rel.as_posix() not in REQUIRED:
            errors.append(f"Unexpected file: {rel}")
            continue
        try:
            content = p.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            errors.append(f"Unreadable text: {rel}")
            continue
        if sensitive(content):
            errors.append(f"Potential secret: {rel}")
        if p.name == "SKILL.md" and not re.match(r"^---\nname: [a-z0-9-]+\ndescription: .+\n---\n", content):
            errors.append(f"Invalid skill metadata: {rel}")
    return errors

if __name__ == "__main__":
    errors = validate(ROOT)
    print("\n".join(errors) if errors else f"PASS: {len(REQUIRED)} allowlisted files; skill metadata and basic secret patterns checked.")
    sys.exit(bool(errors))