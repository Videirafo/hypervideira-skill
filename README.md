# HyperVideiraSkill

Open-source, offline-first playbook and portable toolkit for AI-assisted product, software engineering and creative production.

[Português](README.pt-BR.md) · [Core skill](SKILL.md) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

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

| Command | Function |
| --- | --- |
| doctor / validate | Repository hygiene |
| route / plan | Advisory routing and planning |
| audit | Structural inventory |
| guardian | Heuristic security review |
| qa | Quality report validation |
| memory | Local knowledge database |
| release-check | Release readiness preflight |

Run each command through python hypervideira.py. Consult [CLI documentation](docs/consolidation.md), [quality gates](docs/quality-gates.md), [Auditor](docs/auditor.md), [Guardian](docs/guardian.md), [Orchestrator](docs/orchestrator.md), [Intelligence](docs/intelligence.md) and [release readiness](docs/release-readiness.md).

## Security model

No autonomous execution, remote service, bundled secrets or automatic project changes. The knowledge database is separate, unencrypted and explicitly managed by the operator. Audit and Guardian results are limited heuristic signals. Quality reports require independent evidence review; they do not grant authorization. Use stable authorized checkouts and never include confidential data in public issues or reports.

The VERSION file describes the source version. Published releases are listed on GitHub; version text alone does not constitute a release.

Original synthesis of engineering practices; see [references](REFERENCES.md). Licensed under MIT.

## Adaptive context
Select a bounded instruction bundle with python hypervideira.py context --task "mobile game" --summary. See [harness guide](docs/harness.md).

Preview client-specific instructions with `python hypervideira.py adapter --list`. See [client previews](docs/clients.md).

Governed workflow preflights: see [checkpoints](docs/checkpoints.md).
Research before implementation: see [Research First](docs/research.md).
Reviewed local learning: see [learning guide](docs/learning.md). No automatic training or publication.
Create reviewed skill proposals with the factory command: [Skill Factory](docs/factory.md).
Use the root [SKILL.md](SKILL.md) as a single self-contained entry point. For explicit continuity, see [Context Recovery](docs/recovery.md).
Review specialist evidence with the [Evidence Council](docs/council.md).
Measure local context assembly with the [Performance Engine](docs/performance.md).
Discover built-in capabilities using the [Capability Catalog](docs/catalog.md).
See [integrated qualification](docs/qualification.md) for cross-command regression coverage and limitations.
