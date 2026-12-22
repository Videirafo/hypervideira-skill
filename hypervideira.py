"""Portable entry point for the existing HyperVideiraSkill modules."""
import argparse
import json
import sys

from scripts import documentary, team_workflow
from scripts import learning_expansion, adapters, audit, catalog, checkpoints, council, creative_validator, editorial_batch, editorial_bridge, editorial_editor, editorial_exchange, editorial_media_qa, editorial_native, editorial_pilot, editorial_plan, editorial_publication, editorial_queue, editorial_render, editorial_review, harness, guardian, intelligence, learning, orchestrate, performance, prompt_intelligence, quality_gate, recovery, release_check, research, route, skill_factory, validate

from scripts import portfolio_gate, agent_runtime, agent_catalog, skill_static_audit, skill_bench
from plugins.hypervideiraskill.tools import editing_contract

COMMANDS = {
    "team": (team_workflow.main, "Review team workflows, private checkpoints and candidate agent routes"),
    "skill-bench": (skill_bench.main, "Prepare a reviewed Tier 3 dataset for an audited package"),
    "skill-audit": (skill_static_audit.main, "Evaluate independent skill packages with Tier 1"),
    "agent-catalog": (agent_catalog.main, "Filter by loader evidence and reviewed runtime checks"),
    "editing-contract": (editing_contract.main, "Preflight edit intervals and caption visibility"),
    "agent-runtime": (agent_runtime.main, "Bounded local jobs, receipts and learning candidates"),
    "portfolio-gate": (portfolio_gate.main, "Read-only commercial and audiovisual release triage"),
    "learning-expansion": (learning_expansion.main, "Plan creative and secure engineering workflows"),
    "editorial-publication": (editorial_publication.main, "Retrospective publication observations"),
    "documentary-plan": (documentary.main, "Compile board and vintage frame jobs plus SRT"),
    "editorial-media-qa": (editorial_media_qa.main, "Measure technical media delivery quality"),
    "editorial-exchange": (editorial_exchange.main, "Local review packets and scoped metrics import"),
    "editorial-native": (editorial_native.main, "Revision-pinned Motion Pro native handoff"),
    "editorial-editor": (editorial_editor.main, "Offline interactive style editor"),
    "editorial-batch": (editorial_batch.main, "Bounded local editorial batch"),
    "editorial-pilot": (editorial_pilot.main, "Explicit one-job local pilot"),
    "editorial-bridge": (editorial_bridge.main, "Local timeline handoff and brand snapshots"),
    "editorial-render": (editorial_render.main, "Local bounded editorial preview"),
    "editorial-queue": (editorial_queue.main, "Persistent local editorial queue"),
    "editorial-plan": (editorial_plan.main, "Offline editorial planning and metrics"),
    "editorial-review": (editorial_review.main, "Offline editorial review"),
    "creative-validate": (creative_validator.main, "Offline audiovisual scene contract preflight"),
    "prompt": (prompt_intelligence.main, "Compose contextual prompt patterns and review evidence"),
    "catalog": (catalog.main, "Discover built-in capabilities and overlap signals"),
    "performance": (performance.main, "Measure local context assembly efficiency"),
    "council": (council.main, "Review specialist evidence and unresolved findings"),
    "recovery": (recovery.main, "Review a project-scoped continuity snapshot"),
    "factory": (skill_factory.main, "Render a reviewed skill proposal"),
    "research": (research.main, "Review structured research evidence"),
    "learning": (learning.main, "Review and recall local learning candidates"),
    "checkpoint": (checkpoints.main, "Validate a governed workflow checkpoint"),
    "adapter": (adapters.main, "Render a client-specific instruction preview"),
    "context": (harness.main, "Prepare a bounded advisory instruction bundle"),
    "guardian": (guardian.main, "Offline security signal review"),
    "release-check": (release_check.main, "Evaluate stable release prerequisites"),
    "audit": (audit.main, "Read-only project inventory"),
    "memory": (intelligence.main, "Explicit local knowledge records"),
    "plan": (orchestrate.main, "Advisory workflow and review"),
    "qa": (quality_gate.main, "Validate quality report structure"),
}

def doctor():
    errors = validate.validate(validate.ROOT)
    return {
        "version": (validate.ROOT / "VERSION").read_text(encoding="utf-8").strip(),
        "modules": list(validate.MODULES),
        "public_files": len(validate.REQUIRED),
        "repository_validation": "fail" if errors else "pass",
        "guardian": "not_integrated" if "guardian" not in validate.MODULES else "listed",
        "release": "not_authorized",
        "limitations": "File validation does not certify security or runtime compatibility",
    }

def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(description=__doc__, add_help=True)
    parser.add_argument("--version", action="store_true")
    parser.add_argument("command", nargs="?", choices=["doctor", "validate", "route", *COMMANDS])
    parser.add_argument("args", nargs=argparse.REMAINDER)
    options = parser.parse_args(argv)
    if options.version:
        if options.command:
            parser.error("--version cannot be combined with a command")
        print((validate.ROOT / "VERSION").read_text(encoding="utf-8").strip())
        return 0
    if options.command is None:
        parser.print_help()
        return 0
    if options.command in COMMANDS:
        return COMMANDS[options.command][0](options.args)
    if options.command == "route":
        task_parser = argparse.ArgumentParser(prog="hypervideira route")
        task_parser.add_argument("task")
        task = task_parser.parse_args(options.args).task
        print(json.dumps({"modules": route.route(task), "advisory": True}, indent=2))
        return 0
    check_parser = argparse.ArgumentParser(prog="hypervideira " + options.command)
    check_parser.parse_args(options.args)
    if options.command == "doctor":
        report = doctor()
        print(json.dumps(report, indent=2))
        return int(report["repository_validation"] != "pass")
    errors = validate.validate(validate.ROOT)
    print(json.dumps({"status": "fail" if errors else "pass", "errors": errors}, indent=2))
    return int(bool(errors))

if __name__ == "__main__":
    raise SystemExit(main())
