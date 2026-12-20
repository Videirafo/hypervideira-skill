"""Render client-specific instruction previews, never install or execute them."""
import argparse
import hashlib
import json
import sys

if __package__:
    from .harness import prepare, PROFILES
    from .privacy import inspect
else:
    from harness import prepare, PROFILES
    from privacy import inspect

TARGETS = {
    "codex": "AGENTS.md",
    "claude-code": "CLAUDE.md",
    "cursor": ".cursor/rules/hypervideira.mdc",
    "opencode": "AGENTS.md",
    "vscode": ".github/copilot-instructions.md",
    "copilot": ".github/copilot-instructions.md",
    "gemini-cli": "GEMINI.md",
    "hermes": None,
    "openclaw": None,
    "pi": None,
    "chatgpt": None,
    "generic": None,
}
HEADER = (
    "# HyperVideiraSkill — reviewed instruction preview\n\n"
    "Use only for the reviewed task and scope. Existing project guidance and client "
    "permissions remain authoritative. This text does not authorize tool execution, "
    "installation, publication, spending or changes to production. Source headings "
    "identify files in the toolkit, not files in the destination project. Read the "
    "original toolkit when additional guidance is needed. Do not persist task-specific "
    "instructions as permanent project rules without review.\n\n"
)
CURSOR_HEADER = (
    "---\n"
    "description: HyperVideiraSkill reviewed task guidance\n"
    "alwaysApply: false\n"
    "---\n\n"
)

def catalog():
    return [{"client": name, "suggested_path": path,
             "activation": "manual_reference" if path is None or name == "cursor" else "project_scope_after_manual_review"}
            for name, path in TARGETS.items()]

def render(client, task, profile="standard", budget=None):
    if client not in TARGETS:
        raise ValueError("Unknown client")
    report = prepare(task, profile, budget)
    result = {
        "schema": 1, "client": client, "suggested_path": TARGETS[client],
        "profile": profile, "decision": report["decision"],
        "installed": False, "external_actions": "not_authorized",
        "native_runtime_verified": False,
    }
    if report["decision"] == "NO-GO":
        result["reason"] = report["reason"]
        return result
    result["omitted_modules"] = report["omitted_modules"]
    result["selected_files"] = report["selected_files"]
    result["bundle_chars"] = report["used_chars"]
    if report["omitted_modules"]:
        result["decision"] = "NO-GO"
        result["reason"] = "incomplete_selected_context"
        return result
    roles = "## Advisory review responsibilities\n\n" + "".join(
        "- " + r["id"] + ": " + r["objective"] + "\n" for r in report["roles"]
    ) + "\n"
    content = (CURSOR_HEADER if client == "cursor" else "") + HEADER + roles + report["instruction_bundle"]
    if inspect(content):
        result["decision"] = "NO-GO"
        result["reason"] = "public_privacy_signal"
        return result
    result.update({
        "decision": "READY_FOR_HUMAN_REVIEW",
        "content": content,
        "content_chars": len(content),
        "sha256": hashlib.sha256(content.encode("utf-8")).hexdigest(),
    })
    return result

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--list", action="store_true")
    choice.add_argument("--client", choices=TARGETS)
    parser.add_argument("--task")
    parser.add_argument("--profile", choices=PROFILES, default="standard")
    parser.add_argument("--budget", type=int)
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    args = parser.parse_args(argv)
    if args.list:
        if args.task is not None or args.budget is not None or args.format != "json":
            parser.error("--list only supports the client catalog")
        print(json.dumps(catalog(), indent=2))
        return 0
    if args.task is None:
        parser.error("--task is required for rendering")
    try:
        result = render(args.client, args.task, args.profile, args.budget)
    except (OSError, ValueError):
        parser.exit(2, "Invalid task or instruction source\n")
    if args.format == "markdown":
        if result["decision"] != "READY_FOR_HUMAN_REVIEW":
            print("Preview blocked; inspect JSON result.", file=sys.stderr)
            return 1
        sys.stdout.buffer.write(result["content"].encode("utf-8"))
    else:
        print(json.dumps(result, ensure_ascii=True, indent=2))
    return int(result["decision"] != "READY_FOR_HUMAN_REVIEW")
