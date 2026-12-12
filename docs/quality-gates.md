# Mandatory quality control

Every task must select relevant gates and report real evidence. A missing, failed or unverified gate blocks the quality decision. Non-applicability requires a written reason; core gates cannot be skipped. A report passing the validator does not establish the truth of its evidence or authorize deployment.

Core: scope, security, privacy, cost, tests, evidence.
Conditional: accessibility, performance, rollback, rights.
For interface work, require the Design Engine reference review, project-specific DESIGN.md, structural check (`python3 scripts/design_gate.py path/to/DESIGN.md`) and independent rendered review of originality, responsive behavior, accessibility and performance. A structural pass is not visual approval.
Creative Motion additionally requires identity preservation, temporal consistency, material-appropriate motion, lighting and texture, mobile performance, static fallback, prompt provenance and audio synchronization (for silent output, explicitly document the verified absence of unwanted audio). No paid API or service without approval.

Use templates/qa-report.json. Update the revision to the reviewed artifact; cite actual commands, screenshots or test records without exposing private data. Run:

    python3 scripts/quality_gate.py path-to-report.json

The template deliberately fails until completed. examples/qa-example.json is a synthetic test fixture only, not release evidence. For external work store real reports privately when necessary. Reviewers must verify evidence independently. GitHub CI checks this repository's validator and test suite; it cannot certify other projects or generated videos.

For narrated and programmatic media, additionally verify the final voice recording, measured or explicitly estimated alignment, scene/asset reference integrity, revision-bound storyboard and audio approvals, sampled rendered frames and actual export metadata. Test character identity, framing, caption collisions, safe areas and diacritics, voice intelligibility, clipping, sound timing and cancellation or failure recovery when applicable. Genre-specific conventions are presets, not universal gates. Keep real project evidence private; written specifications are not rendered outputs.
