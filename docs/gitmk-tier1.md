# GMK06 — isolated Tier 1 pilot

On 2026-12-27, six complete immutable Git trees and the two preflight snapshots were reconciled. Of 365 catalog entries, 312 have other files in their skill folder. The first pilot selected 12 regular instruction-only folders without prior heuristic signals, nested license paths or name conflicts, with a matching root license observation. These are conservative selection criteria, not proof of dependency closure or rights.

Each selected SKILL.md was downloaded by its Git blob ID, checked against the existing SHA-256 and byte count, and staged privately with the exact observed root license text. Source instructions were not executed. SkillEvaluator 1.5.0 was installed in a temporary Python environment, with no model credentials. The first Tier 1 execution returned exit 1 and 12 incomplete results due to missing required scanners. The pinned SkillSpector 2.13.7 wheel and Gitleaks 8.30.0 archive were downloaded from their official releases and verified against the evaluator's pinned SHA-256 values. The second run used those verified local scanners, no LLM and two workers:

    skillevaluator validate packages --tiers 1 --no-llm --workers 2 --report json --output-dir reports
    python -m scripts.gitmk_tier1 --trees private-trees.json --packages packages --reports reports --exit-code 0

Second run: 12/12 static passes, exit 0, no incomplete scans; 83 of 84 harness predictions load and one is degraded. These predictions are not runtime executions. The public evidence contains only repository paths, Git object IDs, package and report digests, and summarized verdicts; raw third-party content and raw reports remain outside the repository.

The remaining 353 entries are not evaluated, not failed by Tier 1. Reasons overlap: 312 companion-file signals, 231 prior heuristic signals, eight nested license paths and three name conflicts. Before further batches, verify the complete dependency closure, notices and applicable rights, resolve overlaps, and stage isolated packages. No individual license clearance, runtime test, MCP activation, production deployment or paid service is claimed.
