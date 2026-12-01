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
