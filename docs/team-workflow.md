# Team workflow 3.8

The team command adds 22 original business workflows to the existing 100 granular skills. It selects at most three existing specialists, requires inputs and acceptance criteria, and produces a review-only plan. It does not launch remote agents or perform business actions.

    python hypervideira.py team list
    python hypervideira.py team plan --workflow campaign-optimization --agent codex

## Private checkpoint

Initialize the existing knowledge database outside the source checkout with memory. Prepare a reviewed snapshot using templates/handoff.json and supply its exact project alias and revision separately.

    python hypervideira.py memory --db ../private-memory.sqlite3 init
    python hypervideira.py team save --db ../private-memory.sqlite3 --project demo --revision REVISION --snapshot ../reviewed-handoff.json
    python hypervideira.py team resume --db ../private-memory.sqlite3 --project demo --revision REVISION

Replace REVISION with a valid 40-digit revision. The database must be owner-only on POSIX; the host authenticates the operator and controls access. Save is content-idempotent and appends distinct reviewed snapshots. Resume selects the newest within the exact project and revision and validates integrity and schema. Body disclosure requires --include-body. A revision change requires a newly reviewed snapshot. Do not store credentials or use notes as authorization. These are local records, not encrypted cloud memory or independently authenticated evidence.

## Local delegation

Use the existing agent-runtime queue with capability team-plan and argument equal to an allowlisted workflow. The local worker produces the plan and a revision-scoped receipt. Existing leases, attempts, cancellation, idempotency and isolation still apply. The result is a local plan, never proof of remote execution.

## Agent selection and fallback

    python hypervideira.py team route --workflow team-coordination --audit ../audit --evidence ../reviewed-agents.json --policy ../route-policy.json --classification private --budget 0

The operator provides actual current package audit and agent evidence in the existing agent-catalog format. Policy is a JSON array of unique canonical agent names, authorized/verified/healthy booleans, nonnegative cost, capability names, local_inference or approved_private/approved_sensitive. These are operator assertions, not autodetected facts. The intersection includes only agents approved on every required skill and within the declared policy. No current evidence means no route; unknown sensitivity is treated restrictively. Flags --partial or --side-effect block alternatives. Candidates are ordered by the existing cost filter, at most three, and every attempt needs fresh human review; there is no network dispatch, authentication bypass, automatic retry after partial output, or claim of real fallback execution. Review total accumulated costs separately before further attempts.
