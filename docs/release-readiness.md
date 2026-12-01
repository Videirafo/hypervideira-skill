# Stable release readiness

Run `python hypervideira.py release-check` to inspect structural prerequisites. It returns NO-GO until required modules and release evidence are present. Provide a local JSON report with revision, quality_report (the general QA report for that revision), and platforms.linux and platforms.windows objects containing status, revision and evidence.

The check does not authenticate evidence, test the target, publish a release or certify security. A structurally complete report is ready for human review only. Review the actual Guardian implementation, CI results, secret hygiene, licenses, documentation and platform coverage before authorizing release. Keep evidence outside the repository if it contains private information.

Guardian integration is present; stable promotion still requires verified release evidence. VERSION remains unchanged. Normal development CI tests the gate's refusal behavior, not publication readiness.
