# AgentOS reference intake

The external list is a separate metadata index; the master skill and native modules remain unchanged. The 1,000 records point to the selected upstream revision. Source labels and source-repo hints are claims from upstream, not a legal determination. The upstream repository also distinguishes code licensing from content licensing. Consult original license files and dependency terms before any reuse. No external skill body or companion file is distributed here.

Use Python 3.11+ and run from the checkout in VS Code:

    python scripts/agentos_catalog.py
    python scripts/agentos_catalog.py --query blender --client codex
    python scripts/agentos_catalog.py --csv path-to-reviewed.csv --archive path-to-reviewed.tar.gz
    python scripts/agentos_catalog.py --csv path-to-reviewed.csv --archive path-to-reviewed.tar.gz --apply

Download the CSV from the AgentOS guide and the archive for the full upstream commit recorded in the catalog. The importer is offline, verifies the fixed CSV shape and selected member paths, hashes source inputs and selected contents, rejects missing, duplicate or malformed records and bounds compressed and expanded sizes. It never extracts archive members to disk or runs them. Nonselected symbolic links are skipped, never followed. SHA-256 proves byte identity, not authenticity. A changed snapshot requires an explicit reviewed-change flag; the upstream revision is intentionally fixed and a new revision requires a code review.

Flags are lexical leads, not exploit findings. Companion-file counts are not a dependency audit. Native name/hash overlaps stay marked and must not replace native skills; near-semantic overlap remains manual review. Client search is advisory for Claude Code, Codex, Copilot, Hermes, OpenClaw, Pi and Antigravity. No native client execution or installation is inferred.

SkillEvaluator Tier 1 is a separate gate. Use the approved local 1.5.0 evaluator in a quarantined environment to audit reviewed source packages, including their companion files and licensing. Do not use recorded metadata as Tier 1, security or runtime approval. The integration exposes candidate selection and exact hashes for a private audit handoff. Tier 2/3, agent execution and spending are not authorized by this catalog. Store private evidence outside the repository and retain raw reports for human review.

The existing test matrix runs the catalog tests through unittest discovery. The external list is never fetched in CI. The fixed Git snapshot can be served by a read-only MCP discovery adapter after its catalog and adapter PRs are reviewed. Until then, runtime discovery is not deployed.

For a private operational checkpoint, record the catalog revision, source hashes, counts, last reviewed item and blocked gates in the existing memory system. Do not store source bodies, personal information or credentials in the checkpoint.
