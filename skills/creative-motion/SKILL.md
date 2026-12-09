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

Historical map/SVG presets: research dated borders, names and flags; keep source and date metadata, distinguish schematic geography from verified maps. Use separate relief/atmosphere, territory, props, persistent articulated characters and screen-space labels/captions; smooth camera transitions and sparse one-shot foley. For physical 2.5D use clean day/night plates, alpha sprites and physical props rather than neon routes; for vector maps use clipped geographic fills, persistent territory state and deterministic poses. Inspect each territorial change, label collision and map continuity; never present generated geography as evidence.

For design-to-video, load skills/design-to-motion/SKILL.md; compile normalized timed layer states offline, preserve token IDs, and test real render fidelity.

For multi-project work, share a reviewed contract and original reusable components only where compatible; retain independent repositories, data, deployments and release decisions. Keep project-specific handoffs in private scoped memory, not this public skill. Evaluate third-party ideas without copying unlicensed assets or source. Never install tools or models, spend, upload private media or publish without the applicable authorization.

For campaign/UGC editing, character continuity, independent voice tracks and multi-take assembly, use docs/editorial-motion.md and the offline editorial plan checker. Validate the final cut and audio separately; keep source rights and evidence private.
For identity sheets, material motion, technical HUD and offline Blender/camera pose contracts, consult docs/competency-expansion.md and run the competence checker. Use approved visual references and verify actual frames; synthetic medical illustrations are never diagnostic evidence. Review 3D extension provenance and isolate execution; no arbitrary remote Python.

For original historical or legendary vertical ink cartoons (desenho-animado-historia), use docs/historical-svg-shorts.md: SVG-only original assets, sequential approval gates, 12 FPS deterministic playback, synthesized cut sound, caption safe areas and verified sponsorship research only after video approval.

For selection of video engines, consult docs/video-engine-selection.md and use scripts/video_engine.py with reviewer-supplied capability, cost and hardware evidence. Never substitute generative imagery for an SVG-only preset or invoke an external engine automatically.

For PT-BR narration direction, reviewed local voice import and synthesized foley mixing, use docs/sound-design.md and scripts/sound_design.py; require actual listening review and preserve the historical SVG-only HTML contract. The mixer does not generate speech.

For original articulated 2D character previews, consult docs/character-engine.md and scripts/character_engine.py. Use deterministic nested SVG groups and authored visemes; verify the actual browser preview and do not claim automatic lip sync or physical foot locking.

For opt-in layered environments with deterministic lighting, weather, foreground framing and animated props, consult docs/world-engine-pro.md; the existing design_av renderer accepts the worldPro track without changing legacy projects. Review actual rendered frames.

For authored camera keyframes, bounded tracking and simulated 2.5D orbit, use docs/cinematic-camera.md and the optional cameraPro track in design_av. Review actual frames; no claim of true 3D motion or object recognition.

For deterministic 2D circle dynamics and frame-indexed impact cues, use docs/physics-engine.md and the optional physics track of design_av. Review motion and sound before adoption; this is not a full rigid-body solver.

For a reviewed installed local Piper voice, use docs/neural-voice.md and scripts/neural_voice.py; generate exact frame-slot WAVs and approve actual listening before mixing. Kokoro and LiteRT are candidates only. Never invent phoneme alignment or claim emotional acting from speed presets.

For resumable local solid-layer storyboard rendering, use docs/hybrid-render.md and scripts/hybrid_render.py. Verify segment digests and final frame count; no remote dispatch or AV scene support is implied. Keep job data private.

Run scripts/media_quality.py as a module for bounded offline MP4 technical QA (docs/media-quality.md). Treat all metric warnings as review signals and require actual artifact-bound human approval; never infer identity or lip sync from duration alone.

Use docs/creative-studio.md for the integrated local render and artifact review pipeline. Do not confuse neutral handoff, local demo or runtime availability with production release; the full external and distributed adapters remain gated.

For second-generation segmented AV, clean narration-bound imported phonemes, synthesized ambience and thirty-second showcases, see docs/creative-studio-p21-p30.md. Require artifact review and distinguish temporary segmentation from persistent resumption; never certify untested external runtimes.

For portable 3D scene import tests, planar two-bone IK, stereo sound, scene editing and a private unapproved narration preview, use docs/creative-studio-p32-p40.md. A preview must never stand in for listening approval or a publishable artifact. Three.js import and animation evaluation are not WebGL or Blender rendering evidence.

For bounded sandboxed WebGL2 fixtures, skinned GLB export, facial morphs, planar-target 3D two-bone IK, multitrack editing and private narrated previews, use docs/creative-studio-p41-p50.md. Do not equate local WebGL success to Blender, distributed rendering or release approval.

For a consistent customizable original avatar, measured narrative segments, per-scene restart and digest-bound thirty-second 3D preview, use docs/creative-studio-p51-p60.md. Secondary cloth-like motion and amplitude-driven facial morphs are not physically solved fabric or phoneme alignment. Do not certify artistic readiness from technical metrics.

For P61–P100 local studio prototype, use docs/creative-studio-p61-p100.md: a stationary presenter stage, real WebGL editor, authored narrative templates, private SQLite registry, resumable local scene rendering, worker recommendation and integrity-checked delivery. Do not treat advisory worker selection, preview status or local project management as commercial publication approval or remote dispatch.

Select style before engine: see docs/studio-style-consolidation.md for code motion and dialogue cartoon briefs, distinct from cinematic 3D. Never present an external illustration, caption-only cartoon or advisory brief as a finished integrated dialogue renderer. Prioritize artifact access and real release readiness.

For finite personal compute experiments and local knowledge retrieval, consult docs/compute-lab-research.md; keep references, observed results and production eligibility separate.

For the optional local Intelligence Lab V11–V16 extension, see docs/intelligence-lab-v11-v16.md: provenance-scoped knowledge, reviewed memory, customizable rigid rig, imported phone timing, preview rendering and verified manual transfer. Keep private data out of public repositories and do not claim distributed dispatch or acoustic alignment without real evidence.

For creative editing and sound design, load skills/creative-motion/creative-editing/SKILL.md and its offline plan validator. Use decupagem, frame-locked J-Cuts, motivated inserts, consistent letterings/captions, SENTIR color direction, dialogue/dynamism/telepathy and event-based SFX. The original presets and 15/30/60-second templates are planning contracts, not rendered video or verified engine adapters. Require actual listening, visual review and rights evidence before publication.
