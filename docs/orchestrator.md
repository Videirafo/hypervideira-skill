# Orchestrator — development candidate

This offline advisory planner combines the existing router and quality report validator. It is not an autonomous agent or a command runner. It requires no API key, server, credential or dependency.

    python3 scripts/orchestrate.py --task "jogo mobile"
    python3 scripts/orchestrate.py --state templates/workflow-state.json

The template intentionally returns NO-GO until completed. Keep the real report private where necessary. Fill the revision, profile, each stage's status and evidence, and a complete quality_report following templates/qa-report.json. The report must refer to the same revision and profile. Only pass is accepted for mandatory stages. READY_FOR_HUMAN_REVIEW means structural validation, not authenticated proof, security certification or deployment authorization.

The Guardian release is a separate prerequisite before promoting this candidate to v1.4.0. This branch deliberately does not change VERSION.
