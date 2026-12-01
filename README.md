# HyperVideiraSkill

Open-source, tool-agnostic playbook for AI-assisted software engineering, product development and creative production.

[Português](README.pt-BR.md) · [Core skill](SKILL.md) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md)

## Quick start

Clone the repository, open it in your editor, and ask your coding assistant to read `AGENTS.md` and `SKILL.md`. Select only the modules relevant to the task. Review the plan and evidence before approving any external action.

```sh
git clone https://github.com/Videirafo/hypervideira-skill.git
cd hypervideira-skill
python3 scripts/validate.py
python3 -m unittest discover -s tests
```

Works offline with Python 3.10+ for validation; no runtime dependencies, service accounts, network calls or API keys are required. Skill instructions are portable guidance, not an MCP server or a security sandbox. Agent-specific installation and tool permissions depend on your client.

## Modules

| Module | Purpose |
| --- | --- |
| [Product](skills/product/SKILL.md) | Validate problems and specify outcomes |
| [Engineering](skills/engineering/SKILL.md) | Architecture, simplicity, implementation |
| [Security](skills/security/SKILL.md) | Threat modeling and least privilege |
| [Quality](skills/quality/SKILL.md) | Evidence, testing and accessibility |
| [Release](skills/release/SKILL.md) | Approvals, rollback and documentation |
| [Creative Motion](skills/creative-motion/SKILL.md) | Reference-driven imagery and animation |
| [Automation](skills/automation/SKILL.md) | Governed tool selection and execution |

Use the [specification](templates/spec.md), [review](templates/review.md), [release](templates/release.md) and [creative brief](templates/creative-brief.md) templates. See the [fictional example](examples/example.md).

This is an original synthesis of engineering practices, not a distribution of third-party skill packs. See [REFERENCES.md](REFERENCES.md).

License: MIT. No affiliation with referenced projects is implied.

## v1.1 workflow

Use the offline advisory router: `python3 scripts/route.py "mobile game"`.
See [client instructions](docs/clients.md) and [mandatory quality gates](docs/quality-gates.md).
Additional modules: [SaaS](skills/saas/SKILL.md), [mobile](skills/mobile/SKILL.md), [games](skills/games/SKILL.md), [UX/UI](skills/ux-ui/SKILL.md).
The [QA template](templates/qa-report.json) must be completed with actual evidence; the [prompt library](templates/prompts.md) is reusable. The router and QA validator run locally without dependencies.

## v1.2 offline auditor
Run `python3 scripts/audit.py /path/to/project` for a bounded read-only structural inventory. See [auditor documentation](docs/auditor.md) and [skill](skills/auditor/SKILL.md). Results are aggregate heuristic signals, not security certification.

## Orchestrator development candidate
The [advisory planner](docs/orchestrator.md) prepares a governed workflow without executing external actions. Release numbering remains unchanged until Guardian is integrated.

## Intelligence development candidate
[Local knowledge records](docs/intelligence.md): explicit decisions, lessons and solutions in a private SQLite database outside Git. No automatic collection or synchronization. Release numbering remains unchanged.

## Consolidation candidate
Use the portable entry point: `python hypervideira.py --help`. See [consolidation instructions](docs/consolidation.md). The Guardian integration and stable release remain pending.

Stable release preflight: `python hypervideira.py release-check`. See [release readiness](docs/release-readiness.md). Guardian remains a prerequisite; no stable release is authorized by this command.

Guardian integration candidate: `python hypervideira.py guardian . --strict`. See docs/guardian.md. Stable release remains subject to independent review.
