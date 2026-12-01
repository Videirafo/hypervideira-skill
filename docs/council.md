# Evidence Council

A single skill can use different review lenses. Product checks intended outcomes, architecture checks boundaries and tradeoffs, engineering checks the implementation, security checks trust and privacy, and quality checks acceptance evidence. Ask separate authorized reviewers when available; one assistant applying multiple lenses is not independent review.

Copy templates/council-report.json to a private location. Record the exact reviewed revision, each role's declared reviewer alias, status and actual evidence. Record findings with role, severity, status, description and evidence. A resolved finding requires actual retest evidence; the validator only checks that the field is populated. All roles must pass, and every open finding blocks readiness, irrespective of majority. Never invent a reviewer or a test.

    python hypervideira.py council --report council-report.json --revision FULL_GIT_COMMIT_SHA

Optional integration with the existing workflow checkpoint:

    python hypervideira.py checkpoint --event before-release --state workflow-state.json --revision FULL_GIT_COMMIT_SHA --council council-report.json

The flag requires the council report to pass structural checks in addition to existing QA and workflow gates. It is not mandatory unless explicitly supplied. The report is local, read-only and emits counts, fixed blocker codes and an integrity digest on success, not review text. Use sanitized aliases and evidence; keep private records out of public Git. Neither reviewer identity, independence, evidence truth nor Git provenance is authenticated. No model calls, agent creation, network requests, merge or deployment are performed.
