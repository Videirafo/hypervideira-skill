"""Offline checks for the intended public repository surface."""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
MODULES = ("product", "engineering", "security", "quality", "release", "creative-motion", "automation", "saas", "mobile", "games", "ux-ui", "auditor", "orchestrator", "intelligence", "guardian", "prompt-intelligence", "premium-low-ticket", "learning-expansion")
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
REQUIRED |= {"scripts/privacy.py", "tests/test_privacy.py", "scripts/git_security_gate.py", "tests/test_git_security_gate.py"}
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
REQUIRED |= {"scripts/creative_validator.py", "tests/test_creative_validator.py", "docs/creative-validator.md", "examples/creative-project.json"}
REQUIRED |= {"scripts/prompt_intelligence.py", "tests/test_prompt_intelligence.py", "docs/prompt-intelligence.md", "templates/prompt-patterns.json"}
REQUIRED |= {"scripts/editorial_plan.py", "scripts/editorial_review.py", "tests/test_editorial_plan.py", "tests/test_editorial_review.py"}
REQUIRED |= {"scripts/editorial_queue.py", "tests/test_editorial_queue.py"}
REQUIRED |= {"scripts/editorial_render.py", "tests/test_editorial_render.py"}
REQUIRED |= {"scripts/editorial_bridge.py", "tests/test_editorial_bridge.py"}
REQUIRED |= {"scripts/editorial_pilot.py", "tests/test_editorial_pilot.py"}
REQUIRED |= {"scripts/editorial_batch.py", "tests/test_editorial_batch.py"}
REQUIRED |= {"scripts/editorial_editor.py", "tests/test_editorial_editor.py"}
REQUIRED |= {"scripts/editorial_native.py", "tests/test_editorial_native.py"}
REQUIRED |= {"scripts/editorial_exchange.py", "tests/test_editorial_exchange.py"}
REQUIRED |= {"scripts/editorial_media_qa.py", "tests/test_editorial_media_qa.py"}
REQUIRED |= {"scripts/editorial_publication.py", "tests/test_editorial_publication.py"}
REQUIRED.add("tests/test_premium_low_ticket.py")
REQUIRED |= {"templates/design.md", "scripts/design_gate.py", "tests/test_design_gate.py"}
REQUIRED |= {"scripts/portfolio_gate.py", "tests/test_portfolio_gate.py", "docs/portfolio-policy.md"}
REQUIRED |= {"scripts/learning_expansion.py", "tests/test_learning_expansion.py", "docs/learning-expansion.md"}
if __package__:
    from .plugin_distribution import PLUGIN_FILES, ASSET_SHA256, valid_asset
else:
    from plugin_distribution import PLUGIN_FILES, ASSET_SHA256, valid_asset
REQUIRED |= PLUGIN_FILES | {"scripts/plugin_distribution.py", "tests/test_plugin_distribution.py"}
REQUIRED |= {"scripts/agent_runtime.py", "tests/test_agent_runtime.py", "docs/agent-runtime.md"}
REQUIRED |= {"scripts/creative_profiles.py", "tests/test_creative_profiles.py", "docs/creative-profiles.md"}
REQUIRED |= {"scripts/creative_production.py", "tests/test_creative_production.py", "docs/creative-production.md"}
REQUIRED |= {"scripts/neural_vision.py", "scripts/word_captions.py", "tests/test_neural_vision.py", "docs/neural-vision.md"}
REQUIRED |= {"scripts/temporal_vision.py", "scripts/depth_geometry.py", "scripts/kinetic_captions.py", "scripts/creative_qualification.py", "tests/test_creative_evolution.py", "docs/creative-evolution.md"}
REQUIRED |= {"scripts/video_tracking.py", "scripts/viseme_preview.py", "tests/test_tracking_visemes.py", "docs/tracking-visemes.md"}
REQUIRED |= {"scripts/facial_handoff.py", "tests/test_facial_handoff.py", "docs/facial-handoff.md"}
REQUIRED |= {"scripts/facial_controls.py", "scripts/similarity_tracking.py", "scripts/phoneme_ctc.py", "tests/test_facial_controls.py", "docs/facial-controls.md"}
REQUIRED |= {"scripts/acoustic_probe.py", ".github/workflows/acoustic-qualification.yml", "docs/acoustic-qualification.md", "tests/test_acoustic_probe.py"}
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
        if rel.as_posix() in ASSET_SHA256:
            if not valid_asset(p, rel.as_posix()):
                errors.append(f"Invalid reviewed image: {rel}")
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
