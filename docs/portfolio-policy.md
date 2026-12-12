# Cross-repository commercial and audiovisual policy

Use this versioned source for every project before changes or release. Read the parent SKILL, the SaaS and Creative Motion modules and quality gates. Apply only relevant requirements; justify non-applicability. Never publish project identities, production receipts, customer data or raw references in this public toolkit. Do not create duplicate repositories or install dependencies merely to satisfy a checklist.

| Cycle | Reusable procedure and completion evidence |
| --- | --- |
| C01 | Inventory owner, canonical repo, exact revision, environment, data categories and commercial model; keep inventory private. |
| C02 | Run portfolio-gate scan; review all eleven controls from the SaaS skill against implementation and runtime. Filenames are leads only. |
| C03 | Implement accessible privacy and terms routes, essential-only defaults, independent optional tracking controls, withdrawal and a support workflow using the native stack. |
| C04 | Store append-only agreement and consent events server-side: subject alias, purpose, legal basis where appropriate, version, action, authoritative timestamp and tenant. Separate required contract acceptance from optional consent. Verify revocation, minimization, retention, authorization and idempotency. |
| C05 | Test pricing and renewal disclosure, sandbox cancellation and refund, signed webhooks, duplicate events, entitlement changes, customer confirmation and applicable statutory rights. |
| C06 | Use two synthetic tenants, positive/negative API and database tests, roles, storage and privileged key checks; never run destructive tests in production. |
| C07 | Evaluate revision-bound evidence; independent legal review and owner approval are separate prerequisites. No automated compliance certification. |
| C08 | Probe installed HyperFrames and FFmpeg; review upstream license and pin versions; render a synthetic composition with the approved local CLI. |
| C09 | Probe Whisper and authorized TTS; measure transcript alignment and listen to Portuguese pronunciation. Do not assume Edge TTS is offline or authorized for commercial use. |
| C10 | Reuse existing job envelope and queue; dispatch only to an approved worker with bounded resources, cancellation and output hashes. No public media transfer by default. |
| C11 | Use the existing creative-validate and editorial-native handoff; inspect native schema and adapter, keep VMotion and Motion Pro deployments independent. |
| C12 | Verify actual MP4, sampled frames, measured audio and subtitle synchronization, rights and revision-bound approvals. Use editorial-media-qa plus human listening and visual review. |

## Commands (run from the skill checkout)

    python hypervideira.py portfolio-gate scan path-to-project
    python hypervideira.py portfolio-gate probe
    python hypervideira.py portfolio-gate batch private-manifest.json new-private-report.json

Batch manifest: JSON list of unique repo aliases, optional path, default_branch and local_branch. Missing checkout remains NO_LOCAL_CHECKOUT; no clone, install or deploy is attempted. Output uses exclusive creation; keep both files private.
    python hypervideira.py portfolio-gate evaluate path-to-private-evidence.json

A scan reports counts of tracked filename signals and UNKNOWN, never PASS. An evaluation requires all eleven statuses and revision-matched evidence for PASS or N/A, with written justification for N/A and separate legal review. Privacy and minimization cannot be skipped by the evaluator; for a purely offline project, evidence may document the absence of personal-data flows. A structurally complete report is only READY_FOR_HUMAN_REVIEW, never permission to publish. Keep the evidence file outside public source control.

For new repos, put a small reference to the approved skill revision in the existing AGENTS.md or project instructions after reviewing existing rules. Do not replace local rules. For existing repos, use an isolated branch and review a narrow patch; never bulk-edit production or archived/third-party repositories. The central policy is not proof that all projects already adopted it.

Official legal basis to verify per deployment: Brazilian Law 13.709/2018, Decree 7.962/2013 and ANPD cookie guidance. Check additional sector-specific obligations with qualified review. No blanket claim of LGPD compliance.
