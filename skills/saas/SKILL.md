---
name: hypervideira-saas
description: Design tenant-isolated SaaS and business workflows.
---
# SaaS
Specify actors, tenant boundaries, entitlement rules and lifecycle. Verify server-side authorization with two synthetic tenants and negative cases. Test concurrent writes, idempotency, migrations and recovery. For billing, use sandbox data and authenticated callbacks; do not enable real charges without consent. Minimize stored personal data.


## Commercial and privacy release gate (Brazil)

Classify the deployment first: internal tool, public information site, consumer commerce, B2B subscription, regulated data, or a combination. Determine the real controller/operator, business identifiers, jurisdiction, purposes, data categories, legal bases, retention, subprocessors and support contacts. Never invent business information or treat a generic template as legal approval. Keep project-specific evidence private.

Audit evidence per deployment and revision:
- Accessible privacy notice, terms, and provider identification/contact as applicable; confirm actual data flows and processors, not just page existence.
- Inventory cookies and tracking. If optional tracking relies on consent, block it before opt-in, make rejection and withdrawal easy, and verify network behavior; distinguish strictly necessary cookies. Do not bundle optional marketing or sensitive-data consent with required contract acceptance. Record version, purpose and time where consent or agreement evidence is required.
- Where subscriptions or consumer sales exist, show full price, recurrence, renewal, conditions, cancellation, refund and applicable statutory withdrawal rights before payment; verify actual cancellation and refund behavior in sandbox. Provide durable confirmation and a support channel. Never create real charges in QA.
- Data minimization, rights-request workflow, deletion/retention policy, processor access, incident response, restricted logs and tested recovery. Health and minors' data need context-specific review; avoid advertising trackers in sensitive workflows.
- Enforce tenant membership and roles on the server and data layer. Where PostgreSQL RLS is used, verify actual deployed policies/grants, anonymous access, storage and API routes; test two synthetic tenants, privileged paths, and denied cross-tenant reads/writes. RLS is an implementation control, not itself a universal legal mandate. Keep privileged credentials server-side.
- Additional regulated business models (including prize promotions) require applicable authorization/legal review before commercial activation. Do not assume a disclaimer legalizes an activity.

Classify each control as PASS (revision-bound evidence), FAIL (observed defect), UNKNOWN (not verified), or N/A (documented reason). Static filenames and keyword searches are leads only. Separate legal signoff, runtime evidence and technical checks; unresolved material risks block commercial release. No production changes or public claims of compliance based solely on this checklist.

Official references: Brazil Law 13.709/2018 (LGPD, consolidated text); Decree 7.962/2013 (electronic commerce); ANPD Guide on Cookies and Personal Data Protection. Verify the current law and applicability with qualified review for each business.
