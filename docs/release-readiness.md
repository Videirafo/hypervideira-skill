# Stable release readiness

Run `python hypervideira.py release-check` to inspect structural prerequisites. It returns NO-GO until required modules and release evidence are present. Copy templates/release-evidence.json outside the repository and complete it with actual evidence. Use python hypervideira.py release-check --report /path/to/report.json --revision FULL_GIT_COMMIT_SHA. Supply the exact 40-character lowercase Git commit SHA. The report must include revision, quality_report (the general QA report for that revision), and platforms.linux and platforms.windows objects containing status, revision and evidence.

The check does not authenticate evidence, test the target, publish a release or certify security. A structurally complete report is ready for human review only. Review the actual Guardian implementation, CI results, secret hygiene, licenses, documentation and platform coverage before authorizing release. Keep evidence outside the repository if it contains private information.

Guardian integration is present; stable promotion still requires verified release evidence. The VERSION file identifies the prepared source version, not the existence of a published release tag. Normal development CI tests the gate's refusal behavior, not publication readiness.

Before publishing, confirm the protected main commit matches the reviewed revision, all required CI jobs passed for that commit, and the owner approves the tag and release. Never publish a tag on a PR branch or bypass a required check.
Release readiness also runs the public Privacy Gate. A detected signal blocks readiness; the generic scan does not replace private identifier review or independent security review.
