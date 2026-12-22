# Orchestrator

This offline advisory planner combines the existing router and quality report validator. It is not an autonomous agent or a command runner. It requires no API key, server, credential or dependency.

    python3 scripts/orchestrate.py --task "jogo mobile"
    python3 scripts/orchestrate.py --state templates/workflow-state.json

The template intentionally returns NO-GO until completed. Keep the real report private where necessary. Fill the revision, profile, each stage's status and evidence, and a complete quality_report following templates/qa-report.json. The report must refer to the same revision and profile. Only pass is accepted for mandatory stages. READY_FOR_HUMAN_REVIEW means structural validation, not authenticated proof, security certification or deployment authorization.

Use release-check for the separate consolidated release review.

## Optional business function routing

Choose an explicit function to augment the existing plan with specialist candidates:

    python3 hypervideira.py plan --task "campaign review" --business-function marketing
    python3 hypervideira.py plan --task "support workflow" --business-function customer-support

Functions: strategy, technology, customer-support, sales, marketing, creative, analytics, operations, finance, people, procurement.
The planner points to existing granular skill files and returns context checks, a scope boundary and a review requirement. It does not duplicate or install instructions, load private business data, verify agent runtime compatibility or dispatch work. Finance, people and procurement are explicitly partial coverage; additional domain review is required. Keep real business context and evidence outside the public repository. The existing workflow state and quality gates still apply; an advisory route never authorizes external actions.
