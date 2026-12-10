# Prompt Intelligence — PI01–PI12

Source review: external Notion collection titled 500+ Best ChatGPT Prompts, index last edited 2023-02-20; inspected 24 named categories plus one empty page. Rights were not verified: only original Portuguese patterns, category-level counts and conceptual provenance are distributed. Social and influencer sections are identical; top-level numbered Markdown lines are not an exhaustive count of unique prompts. The miscellaneous section contains 42 HTML list items; the other sections contain 375 top-level numbered Markdown lines.

## Workflow
PI01 inventory category provenance; PI02 original PT-BR patterns; PI03 consolidate duplicate concepts; PI04 structured composition; PI05 deterministic contextual selection; PI06 map existing specialist modules; PI07 explicit project-scoped memory handoff; PI08 permission-gated MCP handoff; PI09 creative profile and frame/audio criteria; PI10 SaaS profile and evidence-led growth; PI11 review schema and regression tests; PI12 isolated branch and CI review.

    python hypervideira.py prompt catalog
    python hypervideira.py prompt compose --task "roteiro de video" --profile creative
    python hypervideira.py prompt compose --task "onboarding saas" --profile saas
    python hypervideira.py prompt review path-to-report.json

Review input: object with revision and checks, where each of scope, security, privacy, cost, tests and evidence has status pass and a nonempty evidence reference. A valid structure is not evidence verification. No automatic external writes, LLM calls, memory writes, or tool execution. Connect a real authorized runtime via its existing contracts; store reviewed project records in a private vault, not this public repository. Actual integrations and rendered artifacts require project-specific acceptance. No new dependencies.
