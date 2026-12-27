# GMK07 — companion, dependency and rights inventory

This read-only audit extends GMK06 without modifying or activating any external package. The 2026-12-27 inventory reconciles the 365 GitMK skill entries and both preflight batches with the six pinned recursive GitHub tree listings. It also independently retrieved each nonrecursive root listing and compared the top-level metadata. No source code, scripts, assets or dependency installers were executed.

## Evidence and limits

- 312 of 365 skills have companion files. Across their folders there are 3,035 distinct repository/path entries and 2,735 distinct Git blob IDs; reported sizes total 224,208,900 bytes. These are metadata observations, not a download or full code/asset audit. Equal blob IDs are deduplication leads, not interchangeable rights or scope.
- Filename/mode classification: 961 code, 714 media, 903 text, 437 other, 11 legal controls, 7 manifests and 2 lockfiles. These categories are conservative signals, not MIME or security certification.
- Across the six repositories, 45 filename/dir-based legal/dependency controls were identified. The 43 bounded UTF-8 controls (20 legal, 19 manifests, 4 locks) were retrieved by Git blob ID and verified against their reported byte counts and Git hashes. Two locks exceeded the 256,000-byte bound: uv.lock and pnpm-lock.yaml. They were not retrieved. No raw control text is published.
- For JSON manifests and npm locks the audit records declaration/lock entry counts and available integrity-field counts; for PEP 621/requirements it records bounded counts or parsing limits. This is not a complete SBOM, transitive resolution, advisory check or third-party license clearance. Root and nested notices are scope leads, not legal authorization. Other file formats and references can contain undeclared requirements.
- Important integrity exception: all 1,566 listed non-root subtrees reconstructed to their reported Git SHA-1. The independent nonrecursive root listings agreed with the recursive top-level entries, but all six reconstructed root SHA-1 values differed from the reported root IDs. The exact values appear in the evidence. Their cause is unverified. All 365 records therefore carry root-tree-digest-unverified; resolve the discrepancy against an authorized Git object source before promotion. The previously observed Tier 1 results remain historical static evidence only, not activation approval.

## Reproduce

Prepare private recursive and nonrecursive Git tree JSON maps by repository at the pinned IDs in the catalog. Fetch only eligible regular control blobs, by ID, as private objects with repo, path and content fields. Do not copy external source into this repository.

    python -m scripts.gitmk_companions --trees private-trees.json --roots private-roots.json --controls private-controls.json
    python -m unittest discover -s tests -p test_gitmk_companions.py -v

The report includes per-skill companion metadata digests, control paths, observed blob/SHA-256 digests and review reasons. A mismatched subtree or retrieved blob, duplicate observation or inconsistent independent root listing fails the audit outright. A root digest mismatch is retained as a blocking finding rather than hidden. Inputs are treated as data; reports never authorize runtime execution or distribution.

## Next gate

Reconcile the root discrepancy; then review the complete dependency closure, code, assets, third-party notices and direct/transitive licenses and advisories. Verify any external reference and cross-skill dependency before staging; rerun Tier 1 on the exact package bytes. No runtime verification, individual file-rights clearance, MCP activation, paid service or production change is claimed.

## Follow-up: GMK07.1

The historical root integrity exception was investigated with native Git object databases. See [commit/tree reconciliation](gitmk-tree-reconcile.md) and its revision-bound evidence. The legacy pinned IDs were commits; all six resolve to the reconstructed trees. Other review gates remain blocked.
