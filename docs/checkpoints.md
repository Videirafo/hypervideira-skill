# Governed checkpoints

The checkpoint command reuses the existing workflow-state template, Orchestrator stages and QA policy. It is a read-only preflight, not a background agent, client hook installer, authorization system or release command.

| Event | Required completed stages |
| --- | --- |
| before-implementation | discovery, design, security |
| after-implementation | previous stages and implementation |
| before-review | previous stages and verification |
| after-review | previous stages and review |
| before-release | all seven stages and release review |

Every checkpoint checks the expected full Git commit SHA against the workflow state and quality report, validates scope, security, privacy and cost, and refuses recorded failures. Before review and later events, the entire QA policy must pass. Before release, the complete Orchestrator review must also pass. Required stage evidence cannot be blank. Future unverified stages may remain pending only at earlier events.

Copy templates/workflow-state.json to a private location outside the repository and fill it with actual evidence for the reviewed revision. Use a trusted revision obtained independently from the project checkout. When the implementation changes the revision, revalidate the applicable scope and evidence rather than simply relabeling the old report.

    python hypervideira.py checkpoint --event before-implementation --state private-state.json --revision FULL_GIT_COMMIT_SHA

Exit 0 means structurally ready for human review, exit 1 means blocked, and argument errors return 2. The command emits only fixed codes and stage names, not the original evidence. Keep the report private; do not include real credentials. An operator or CI may call it as an explicit preflight, but native client hook installation and mandatory enforcement outside this repository are not implemented. Evidence authenticity and authorization must be reviewed independently.
