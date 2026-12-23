# Global EGM adoption

Applies to past, current and future authorized projects. This is a policy proposal, not evidence of installation.

## Workflow
1. Inventory existing instructions, branches and tests; preserve dirty work.
2. Elephant drafts a specification with project context.
3. Goldfish reviewers receive only the document and referenced source materials in fresh contexts. If fresh contexts are unavailable, record BLOCKED, never PASS.
4. Operator approves design trade-offs before implementation.
5. Implement on an isolated branch; run project-specific tests and independent code review.
6. Merge only after required checks and approvals. Record SHA, evidence and rollback.
7. Existing projects: bootstrap documentation and review drift; archived projects remain read-only unless explicitly reactivated.

## Hosts
Upstream README documents ChatGPT/Codex desktop plugin, Claude Code, Codex CLI and Antigravity CLI. Other hosts require qualification. See https://github.com/google/elephant-goldfish-model/blob/main/docs/harnesses.md .

## External tools
See tool-catalog.json. Verify upstream source, license, pinned version, permissions, telemetry and cost before installing. No automatic billing, secret sharing, production database writes or advertising changes. Reuse existing infrastructure and avoid redundant installations. No new runtime dependency in the offline core.

## Evidence
Track each repository separately: inventory, design, fresh review, approval, tests, PR, merge and deployment. Missing evidence is pending, not passed.

## Portfolio rollout and acceptance (EGM09–12)

Inventory checkpoint 2026-12-23: 76 remote repositories across three authorized accounts, 41 with local mappings, five forks, zero archived or disabled. Counts are observations, not adoption evidence. Keep private repository names out of this shared distribution.

For each repository, record owner, default branch SHA, dirty-worktree status, existing agent instructions, applicable gates, design/review evidence, CI result and merge SHA. Forks require separate upstream-policy review. Unmapped repositories require authorized isolated checkout before local tests. Never overwrite local changes. Start with the two central integration repositories, then expand in bounded batches. Use existing instructions rather than creating duplicate policy files.

Acceptance: verify actual installation and license for each tool, fresh-context review on each supported host, negative tests for stale evidence and missing approval, existing project CI, independent review, and exact-SHA release checks where applicable. Report blocked and untested separately. Do not mark global homologation complete until every applicable repository has evidence or an explicit approved exclusion. Version changes follow existing release policy; no automatic deployment or paid service activation.
