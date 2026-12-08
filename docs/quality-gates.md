# Mandatory quality control

Every task must select relevant gates and report real evidence. A missing, failed or unverified gate blocks the quality decision. Non-applicability requires a written reason; core gates cannot be skipped. A report passing the validator does not establish the truth of its evidence or authorize deployment.

Core: scope, security, privacy, cost, tests, evidence.
Conditional: accessibility, performance, rollback, rights.
Creative Motion additionally requires identity preservation, temporal consistency, material-appropriate motion, lighting and texture, mobile performance, static fallback, prompt provenance and audio synchronization (for silent output, explicitly document the verified absence of unwanted audio). No paid API or service without approval.

Use templates/qa-report.json. Update the revision to the reviewed artifact; cite actual commands, screenshots or test records without exposing private data. Run:

    python3 scripts/quality_gate.py path-to-report.json

The template deliberately fails until completed. examples/qa-example.json is a synthetic test fixture only, not release evidence. For external work store real reports privately when necessary. Reviewers must verify evidence independently. GitHub CI checks this repository's validator and test suite; it cannot certify other projects or generated videos.

For narrated and programmatic media, additionally verify the final voice recording, measured or explicitly estimated alignment, scene/asset reference integrity, revision-bound storyboard and audio approvals, sampled rendered frames and actual export metadata. Test character identity, framing, caption collisions, safe areas and diacritics, voice intelligibility, clipping, sound timing and cancellation or failure recovery when applicable. For historical maps verify dated geography and source rights, historical flags and labels, continuity of territorial changes and camera, stable character identity, clipping and layer order. Label schematic maps explicitly; inspect actual renders before approval. Genre-specific conventions are presets, not universal gates. Keep real project evidence private; written specifications are not rendered outputs.

For local MP4 deliverables, use the technical media audit described in docs/media-quality.md. A technical pass is not artistic, semantic sync or release approval; bind manual review to the same output digest.
