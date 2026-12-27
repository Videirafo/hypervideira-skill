# GitMK coverage and overlap — GMK05

The second public-source observation covers the remaining 290 MengTo SKILL.md blobs at the existing catalog tree. All 290 matched their recorded Git blob and byte count, with independent SHA-256 hashes, basic frontmatter and path names. Together with the first 75, all 365 catalog entries now have a static content observation; the six root license observations remain in the first snapshot.

Run from the repository root:

    python -m scripts.gitmk_reconcile
    python -m scripts.gitmk_reconcile --details
    python -m unittest discover -s tests -p test_gitmk_reconcile.py -v

The reconciliation requires complete, non-repeated and revision-bound observations. It checks equal SHA-256 within GitMK and against AgentOS; exact name matches against native and AgentOS; and token-set Jaccard similarity (at least two shared tokens and 0.60 similarity) between names. Up to five ranked candidates are shown per source; pair counts include every qualifying candidate. Results are advisory: equivalent functionality cannot be inferred from filenames or identical instruction bodies alone; companion files and permissions matter.

Observed totals: 365 skill files, no identical SHA-256 in the GitMK set or against the AgentOS snapshot, two GitMK rows share a name, one row has an exact name overlap with an existing catalog, six lexical candidate pairs against the native/AgentOS name set and ten distinct internal lexical candidate pairs. The comparison of native skills is name-based, not byte-based. No deletion or activation has occurred. Retain the working native implementation and review candidate overlaps before considering adoption.

Signal counts (not proven vulnerabilities): 177 companion references, 18 credential terms, 83 external write/spend terms, 48 network references, 11 shell/install signals and one instruction-override signal. Review the complete dependency closure, individual license coverage, security and actual SkillEvaluator Tier 1 before runtime tests. No paid service or execution of third-party instructions is needed for this metadata stage. Temporary upstream text is not included in this repository.
