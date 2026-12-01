"""Select a small, bounded instruction bundle without collecting project data."""
import argparse
import json
from pathlib import Path

if __package__:
    from .route import route
    from .validate import ROOT, MODULES, REQUIRED
else:
    from route import route
    from validate import ROOT, MODULES, REQUIRED

PROFILES = {
    "minimal": (12000, 2),
    "standard": (18000, 6),
    "deep": (26000, 15),
}
ROLES = {
    "research": "Verify sources and current constraints before proposing a change.",
    "architect": "Choose the smallest maintainable and reversible design.",
    "builder": "Implement only the approved scope and preserve existing behavior.",
    "reviewer": "Independently examine failure modes, tests and evidence.",
    "security": "Review trust boundaries, permissions and public distribution.",
    "release": "Require evidence, revision matching and explicit approval.",
}
STAGES = ("research", "architect", "builder", "reviewer", "security", "release")
CORE = ("AGENTS.md", "SKILL.md", "skills/security/SKILL.md", "skills/quality/SKILL.md")

def read_instruction(root, name):
    if name not in REQUIRED:
        raise ValueError("Unlisted instruction")
    root = Path(root).resolve()
    path = root / name
    if path.resolve() != path or not path.is_file():
        raise ValueError("Unsafe or missing instruction")
    with path.open("rb") as f:
        raw = f.read(65537)
    if len(raw) > 65536:
        raise ValueError("Instruction exceeds file limit")
    return raw.decode("utf-8").replace("\r\n", "\n")

def prepare(task, profile="standard", budget=None, root=ROOT):
    if not isinstance(task, str) or not task.strip() or len(task) > 4000:
        raise ValueError("Task must contain 1 to 4000 characters")
    if profile not in PROFILES:
        raise ValueError("Unknown profile")
    cap, module_cap = PROFILES[profile]
    budget = cap if budget is None else budget
    if type(budget) is not int or not 1000 <= budget <= cap:
        raise ValueError("Invalid character budget")
    chosen = route(task)
    optional = [m for m in chosen if m in MODULES and m not in ("security", "quality")]
    if profile == "deep":
        optional = list(dict.fromkeys(optional + ["orchestrator", "guardian", "auditor"]))
    def section(name):
        return "### " + name + "\n" + read_instruction(root, name).rstrip() + "\n\n"
    core = [(name, section(name)) for name in CORE]
    if sum(len(text) for _, text in core) > budget:
        return {"decision": "NO-GO", "reason": "mandatory_context_exceeds_budget", "profile": profile, "budget_chars": budget}
    selected = list(core)
    used = sum(len(text) for _, text in core)
    omitted = []
    for i, module in enumerate(optional):
        name = "skills/" + module + "/SKILL.md"
        if i >= module_cap:
            omitted.append(module)
            continue
        text = section(name)
        if used + len(text) > budget:
            omitted.append(module)
            continue
        selected.append((name, text))
        used += len(text)
    return {
        "decision": "REVIEW_REQUIRED" if omitted else "READY_FOR_REVIEW",
        "profile": profile,
        "budget_chars": budget,
        "used_chars": used,
        "selected_files": [name for name, _ in selected],
        "omitted_modules": omitted,
        "roles": [{"id": role, "objective": ROLES[role]} for role in STAGES],
        "instruction_bundle": "".join(text for _, text in selected),
        "automatic_execution": False,
        "project_data_collected": False,
    }

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", required=True)
    parser.add_argument("--profile", choices=PROFILES, default="standard")
    parser.add_argument("--budget", type=int)
    parser.add_argument("--summary", action="store_true", help="Do not emit instruction text")
    args = parser.parse_args(argv)
    try:
        report = prepare(args.task, args.profile, args.budget)
    except (OSError, ValueError):
        parser.exit(2, "Invalid task, budget or instruction source\n")
    if args.summary:
        report.pop("instruction_bundle", None)
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return int(report["decision"] == "NO-GO")
