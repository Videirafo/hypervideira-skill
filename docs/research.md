# Research First

Before implementing a feature, investigate existing code, relevant documentation, alternatives, dependency impact and risks. Prefer reuse or adaptation when evidence supports it, not simply because it is familiar. Compare all three strategies: reuse, adapt and build. Record actual observations, source identifiers and observation dates. A source may be a local file, official documentation or another external reference. Do not include credentials, sensitive customer information or private URLs in public reports.

Copy templates/research-report.json to a private directory. Fill in the exact reviewed Git SHA, objective, sources, topic rationales, option tradeoffs, selected strategy and unresolved questions. The initial template deliberately fails. A blocking unknown prevents readiness.

    python hypervideira.py research --report private-research.json --revision FULL_GIT_COMMIT_SHA

For an explicit research requirement at pre-implementation, combine with the existing checkpoint:

    python hypervideira.py checkpoint --event before-implementation --state private-state.json --revision FULL_GIT_COMMIT_SHA --research private-research.json

The optional research argument also works with later checkpoints. Reports are read-only and output fixed reason codes rather than source content. This is structural validation of manually collected research, not autonomous search, source authentication, license verification or a grant of permissions. A person or authorized research agent must inspect the original sources, review their freshness, and verify the findings. No network request is made by the command.
