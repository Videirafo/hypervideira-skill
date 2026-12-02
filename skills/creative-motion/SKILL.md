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
