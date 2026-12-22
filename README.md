# HyperVideiraSkill

Open-source, offline-first playbook and portable toolkit for AI-assisted product, software engineering and creative production.

[Português](README.pt-BR.md) · [Core skill](SKILL.md) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## Evidence Loop

```mermaid
flowchart LR
  A[Orient] --> B[Choose]
  B --> C[Construct]
  C --> D[Prove]
  D --> E[Carry forward]
  E --> A
  D --> G{Evidence ready?}
  G -->|No| B
  G -->|Yes| H[Human review]
```

| One master skill | 16 specialties | 6 preview formats | MIT |
| :---: | :---: | :---: | :---: |
| [SKILL.md](SKILL.md) | [Catalog](docs/catalog.md) | [Clients](docs/clients.md) | [License](LICENSE) |

**Explore → validate → build → verify → improve.** Every improvement must demonstrate distinct value. See [Capability Fitness](docs/fitness.md).

## Quick start

Requires Python 3.10 or newer. No runtime packages, API keys or privileged installation.

```sh
git clone https://github.com/Videirafo/hypervideira-skill.git
cd hypervideira-skill
python hypervideira.py doctor
python -m unittest discover -s tests
```

Use python3 on Linux or py -3 on Windows if necessary. Open the folder in your editor and ask your assistant to read AGENTS.md, SKILL.md and relevant modules. See [client instructions](docs/clients.md).

## Modules

| Module | Purpose |
| --- | --- |
| [Product](skills/product/SKILL.md) | Problem discovery and specifications |
| [Engineering](skills/engineering/SKILL.md) | Architecture and implementation |
| [Security](skills/security/SKILL.md) | Trust boundaries and authorization |
| [Quality](skills/quality/SKILL.md) | Tests and mandatory quality evidence |
| [Release](skills/release/SKILL.md) | Approval and rollback |
| [Creative Motion](skills/creative-motion/SKILL.md) | Reference-based creative workflows |
| [Automation](skills/automation/SKILL.md) | Governed tool usage |
| [SaaS](skills/saas/SKILL.md) | Tenant isolation and workflows |
| [Mobile](skills/mobile/SKILL.md) | Responsive mobile applications |
| [Games](skills/games/SKILL.md) | Gameplay and verification |
| [UX/UI](skills/ux-ui/SKILL.md) | Accessible interfaces |
| [Auditor](skills/auditor/SKILL.md) | Read-only project inventory |
| [Guardian](skills/guardian/SKILL.md) | Offline security signals |
| [Orchestrator](skills/orchestrator/SKILL.md) | Advisory workflow planning |
| [Intelligence](skills/intelligence/SKILL.md) | Explicit local knowledge records |

## Commands

| Command | Purpose | Guide |
| --- | --- | --- |
| team | Team plans, scoped checkpoints and evidence-gated agent routes | [Guide](docs/team-workflow.md) |
| skill-audit / agent-catalog | Package audits and agent selection | [Guide](docs/catalog.md) |
| skill-bench | Prepare paired Tier 3 cases for an audited package | [Guide](docs/catalog.md) |
| editing-contract | Edit intervals and caption visibility | [Guide](plugins/hypervideiraskill/references/editing-production.md) |
| agent-runtime | Bounded local jobs, receipts and learning candidates | [Guide](docs/agent-runtime.md) |
| portfolio-gate | Commercial and audiovisual release triage | [Read](docs/portfolio-policy.md) |
| doctor / validate | Repository hygiene | [Read](docs/consolidation.md) |
| route / context / adapter | Advisory routing, bounded context and client previews | [Read](docs/harness.md) |
| plan / research | Workflow planning and research evidence | [Read](docs/research.md) |
| checkpoint / council | Stage and specialist review | [Read](docs/council.md) |
| audit / guardian | Inventory, security signals and evidence-based triage | [Read](docs/guardian.md) |
| qa / release-check | Quality and release readiness | [Read](docs/release-readiness.md) |
| memory / learning | Local knowledge and reviewed lessons | [Read](docs/learning.md) |
| recovery | Project-scoped handoff validation | [Read](docs/recovery.md) |
| factory / catalog | Skill proposals and built-in discovery | [Read](docs/catalog.md) |
| performance | Local context assembly measurements | [Read](docs/performance.md) |
| creative-validate | Offline scene contract preflight | [Read](docs/creative-validator.md) |
| learning-expansion | Creative planning and security evidence templates | [Read](docs/learning-expansion.md) |
| prompt | Contextual prompt composition and review | [Read](docs/prompt-intelligence.md) |
| documentary-plan | Compile frame ranges, review frames and SRT captions for a local documentary |
| editorial-plan / editorial-review / editorial-queue / editorial-render / editorial-bridge / editorial-pilot / editorial-batch / editorial-editor / editorial-native / editorial-exchange / editorial-media-qa / editorial-publication | Local editorial planning, metrics and revision review | [Read](skills/creative-motion/SKILL.md) |

Run commands through python hypervideira.py. See [complete CLI guide](docs/consolidation.md), [client previews](docs/clients.md), [quality gates](docs/quality-gates.md), [checkpoints](docs/checkpoints.md), [skill proposals](docs/factory.md), [local memory](docs/intelligence.md), [Auditor](docs/auditor.md) and [Orchestrator](docs/orchestrator.md).

## Security model

No autonomous execution, remote service, bundled secrets or automatic project changes. The knowledge database is separate, unencrypted and explicitly managed by the operator. Audit and Guardian results are limited heuristic signals. Quality reports require independent evidence review; they do not grant authorization. Use stable authorized checkouts and never include confidential data in public issues or reports.

The VERSION file describes the source version. Published releases are listed on GitHub; version text alone does not constitute a release.

Original synthesis of engineering practices; see [references](REFERENCES.md). Licensed under MIT.

## Start with one skill

Read [SKILL.md](SKILL.md) as the single self-contained entry point. Internal modules remain optional depth. Use the [integrated qualification guide](docs/qualification.md) for test coverage and limitations. See the [3.0 migration and release guide](docs/v3.md).

## Portable plugin distribution

The complete 3.6.0 ChatGPT/Codex distribution is in [plugins/hypervideiraskill](plugins/hypervideiraskill/README.md). It contains 100 modular instructions, separate from the native CLI version and its broader capability router.
