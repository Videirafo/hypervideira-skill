---
name: hypervideira-quality
description: Verify acceptance criteria with reproducible tests and evidence.
---
# Quality
Define a test matrix matching risk: unit, integration, end-to-end, authorization, accessibility, performance and regression as applicable. Exercise negative paths and cross-tenant denial with synthetic identities. Record exact commands, environment, outcomes and limitations. Distinguish automated checks from manual checks. Failed or unavailable gates remain visible; no fabricated pass. Prefer isolated validation and independently review high-risk changes.

Mandatory gate policy: see docs/quality-gates.md. A failed or unverified applicable check blocks approval; non-applicability requires a reason. Validate the report with scripts/quality_gate.py, then independently verify its evidence.
