---
name: hypervideira-creative-motion
description: Produce coherent reference-driven images and motion.
---
# Creative Motion
Define purpose, scene, subject, visual style, palette, composition and constraints. Approve a still reference before animation. Describe immutable identity and geometry, material behavior, camera, action beats, final frame, audio and exclusions. Choose aspect ratio, duration and resolution to match the destination; a short single-shot clip is a useful starting point, not a requirement. Material presets: folded paper (creases), mosaic (tile shifts), paper coils (spring and curl), enamel (bounded color flow), embroidery (stitch changes), wood inlay (sliding pieces), glass (refraction and smooth motion), neon (segment switching), repaired ceramic (gold seams). Preserve reference identity across frames, avoid distortion, validate rights and accessibility, and provide static fallback. No external generation or charges without consent.

Mandatory QA: preserve identity, temporal consistency, physically coherent material motion, lighting and textures; verify mobile performance, static fallback, prompt provenance and audio. Verify rights and cost before external use. Never invent evidence. See docs/quality-gates.md.

## Production pipeline (programmatic video)

Use this extension for narrated shorts, documentaries, avatar animation and educational or commercial video. Keep the parent Evidence Loop and existing material presets. Choose only stages relevant to the task.

1. Brief and sources: define audience, narrative genre, destination, cost and asset rights. Distinguish documentary evidence from fiction, folklore and dramatization. Approve the storyboard concept before expensive work.
2. Narrative: define a coherent beat list, visible action per scene and estimated duration. For folklore horror, a proposed preset may use a witness, established rule, violation, escalation, revelation, coherent resolution and circular ending. A 60–80 second vertical 30 FPS clip with 18–30 scenes is an optional genre preset, not a universal requirement.
3. Voice and alignment: support an authorized imported recording or a locally available, license-reviewed TTS engine. Validate pronunciation, pacing and naturalness in the requested language with actual listening. Align to the final recording; distinguish estimated timestamps from measured alignment, allow correction and preserve confidence.
4. Character and world: create consistent turnarounds, proportions, poses, expressions and object interaction; preserve identity and keep intended body parts within frame. Match visible actions, camera, lighting, geography and material to each beat.
5. Scene contract: version JSON with unique asset and scene IDs, integer frames, duration, layers, camera keyframes, voice, captions, sound events, licenses and approvals. Validate intervals and references; round-trip import/export and migrate existing scenes without loss. Never execute imported code or trust asset paths implicitly.
6. Preview and approval: produce real character sheets, storyboard frames, captions and an audible sound timeline. Inspect and fix visible defects before review. Record approval against the actual revision; revalidate changed artifacts.
7. Render and QA: use a suitable existing renderer (e.g. SVG/React-based programmatic video, 3D, or FFmpeg). Separate frontend hosting from heavy render jobs; constrain CPU/RAM, isolate execution, provide progress, cancellation and error states. Verify actual output metadata, sampled frames, opening/middle/end sync, caption readability, diacritics, safe areas, voice intelligibility, ducking and clipping. Compare against the approved baseline and test failed or canceled jobs.
8. Handoff: provide verified outputs and source/scene contract where appropriate, revision, commands, resource use, licenses, open gates and rollback. Separate a proposal, preview, rendered sample and approved final. Do not imply that a written plan is a working engine.

For multi-project work, share a reviewed contract and original reusable components only where compatible; retain independent repositories, data, deployments and release decisions. Keep project-specific handoffs in private scoped memory, not this public skill. Evaluate third-party ideas without copying unlicensed assets or source. Never install tools or models, spend, upload private media or publish without the applicable authorization.

Before rendering a schema-1 interchange project, run the offline creative-validate command; see docs/creative-validator.md. STRUCTURE_PASS is not media verification or render approval. Adapt native formats only after inspecting them.

## Editorial production and review

For recurring social content, keep a private brand profile, permitted references,
source links, a calendar and a queue of distinct deliverables. Review the visual
direction with small alternative previews before a full batch. Start with
drafts; schedule or publish only through explicitly approved accounts and methods.

For each item, record the audience, intended channel, format, brief, asset
hashes and revision. Keep a recoverable checkpoint with the completed stages,
remaining work and artifact locations; use the existing checkpoint and recovery
tools rather than duplicating them. On resume, verify the current revision and
avoid repeating completed work. Confirm actual rendered media, captions,
rights, accessibility, and cost before release. Track authorized performance
data separately and use it for the next editorial experiment.

The offline helper scripts/editorial_review.py checks an editorial state JSON
(schema 1, content, review). Content requires format, brief, audience,
brand_profile, destination and asset_hashes (SHA-256). The review requires the
content revision from revision(content), a decision and evidence-bearing gates
for brand, rights, media, captions, privacy and cost. An edit invalidates review.
A passing result is advisory only: it cannot verify evidence authenticity,
schedule jobs, access accounts or authorize publication. Use the existing
quality gates as well. Keep real state files outside public Git.
Local pilot commands: editorial-plan produces a draft plan; editorial-queue
imports it into a private SQLite database and provides compare-and-set status
transitions. Interrupted renders can be returned to draft deliberately. It does
not run a background worker. editorial-render accepts one planned job and
explicit local FFmpeg/font paths plus an optional authorized recording. It
produces a short technical preview and checks decode and file hash, not
artistic quality. Existing output files are never overwritten. Inspect voice
duration, typography, caption timing and actual preview before acceptance.
For production, build an adapter to the target renderer's native contract,
with independent acceptance evidence. No remote dispatch or social publication
is enabled by these commands.
editorial-bridge builds a hash-bound timeline handoff, versioned private brand registry and escaped static HTML queue snapshot. Supplied frame counts need independent media verification. editorial-pilot explicitly claims one draft job, renders locally, writes its receipt and moves the job to review or failed. Neither command authorizes external dispatch or publishing.

Choose a local editorial-render --style preset: studio, minimal, cinema, tech, editorial or nature. These are original palette/layout variations for technical previews, not a substitute for a reviewed brand profile. Native timeline assembly and timed subtitle tracks require independent renderer evidence and artistic approval.

Use editorial-batch with explicit job IDs (one to eight) for sequential local previews, skipping non-draft jobs and stopping on the first error. For an original animated preview, editorial-render accepts --motion layered: separate timed title, subtitle and moving marker. These are local demonstrations; creative and publication review remain required.

The offline editorial-editor html command takes a planned job JSON and a new
HTML output. Open the generated file locally to choose a preset, motion and
duration, preview them, and export settings. The editorial-editor render
command takes the same job JSON, exported settings JSON and new MP4 output
with explicit --ffmpeg and --font paths (and optional --voice). Settings are
bound to the job revision and revalidated before rendering. Browser previews
are approximate; inspect the actual MP4 before approving. No publication,
remote dispatch, or live brand storage access is enabled by the editor.
The editorial-native command generates a private reviewable native Motion Pro storyboard using an explicitly chosen clean, pinned trusted native checkout and the reviewed skill checkout. It validates job identity, duration, scene envelope and review flags. It does not render, dispatch or publish; review and run the native renderer separately.

Use editorial-exchange packet JOB MEDIA OUTPUT to export only revision-bound job and media hashes and format. This verifies local file bytes, not content quality or identity. It authorizes no publication. Use editorial-exchange metrics CSV OUTPUT with explicit platform, account alias, start, end and provenance (owner_export or synthetic). Canonical CSV header: platform,account,post_id,job_id,period_start,period_end,reach,saves,shares. Normalize official exports explicitly before import; blank metrics remain unknown. Never fabricate missing values or compare unrelated scopes or observation windows. Keep source exports, reports and handoff packets private.

Use editorial-media-qa MEDIA RECEIPT with explicit --ffmpeg and --ffprobe paths, --width, --height, --fps and --frames. Decode real media and measure resolution, frame count, duration, codec, integrated loudness and true peak against the technical preview profile. Hash before and after analysis. A passing result does not imply listening, creative approval or publication authorization. Keep media and receipts private.

Use editorial-publication observe SNAPSHOT OUTPUT to record retrospective Instagram publication observations. The stable ID is scoped by platform, account and media ID; original production lineage stays unknown. Never enqueue these historical observations for rendering. Use editorial-publication compare SNAPSHOT LABELS OUTPUT with explicit per-post analyst labels. Report only observational hypotheses, never infer causal success, sum unique reach across posts or update planning weights automatically. Keep source observations and labels private.


## Reference-driven video engine adapter

Prefer reusing the existing editorial queue, scene contract and media QA. A reference-driven job uses separate private directories for raw footage, authorized style references, and exports; record hashes and keep input immutable. Sample frames and audio at meaningful transitions, then extract an original style sheet with palette, typography, shot rhythm, composition, transitions, captions, sound and exclusions. Distinguish observed features from inference; do not claim a transcript if audio recognition did not run. Preserve style consistency without copying protected footage, branding, or third-party identity.

Capability probes: HyperFrames (HTML composition and frame rendering), FFmpeg/ffprobe (assembly and measurement), Whisper (local transcription with timing), and an authorized TTS adapter (e.g. Edge TTS only after checking service terms, external transfer and cost; never assume offline or commercial rights). Reuse installed equivalents when adequate. Pin tested versions, keep optional engines isolated, use synthetic input for installation smoke tests, and fail closed on missing dependencies. The TTS stage may use a user-supplied voice recording or license-reviewed offline alternative. Keep private media local. Any transfer requires prior, explicit consent for the named provider, material and purpose.

Pipeline: ingest -> style sheet -> storyboard approval -> narration/transcription -> aligned captions -> native timeline -> preview -> actual MP4 -> media QA. Validate Portuguese pronunciation by listening, diacritics, aspect ratio, audio duration, timebase, safe area and synchronization; retain the existing revision-bound publication gates. A dependency probe, transcript, or preview alone is not end-to-end proof. Keep private examples, actual project paths, and raw references outside public Git. Source for optional renderer: the official HeyGen HyperFrames repository (verify current upstream and license before installation).

For edited footage and motion overlays, consult plugins/hypervideiraskill/references/editing-production.md. Run the portable editing-contract preflight before native timeline assembly. It validates frame remapping and caption visibility, not media or rights.

See [documentary-plan](../../docs/documentary.md) for frame jobs and SRT.
