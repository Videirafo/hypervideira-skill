---
name: hypervideira-design-to-motion
description: Convert authorized layered design exports into reproducible editable motion.
---
# Design-to-Motion
Submodule of Creative Motion; load for design-to-video, not for a bare design link.
1. Confirm rights and source revision. Freeze authorized SVG/PNG/MP4 exports and token bindings locally, recording hashes and source identifiers; never fetch Figma during render. Keep credentials local, no telemetry or paid service by default.
2. Import a normalized storyboard using scripts/design_to_motion.py. Frames represent timed states. Preserve stable layer IDs, geometry, opacity and token identity. Match by IDs; for inconsistent source IDs review candidate correspondences by name and geometry manually. Never silently match brand tokens by color.
3. Tween matched geometry and opacity; crossfade when asset or token identity changes. Unmatched layers enter or exit. UI actions need a separate reviewed interaction track; shader or untranslatable motion needs a licensed frozen clip. Do not claim raw Figma, arbitrary HTML, SVG parsing, GSAP or Remotion rendering is implemented by the compiler.
4. Use frame sampling for renderer integration. The compiled JSON is a neutral interchange, not an executable timeline. Bind validated local assets in the renderer; reject unsafe paths, external URLs and executable SVG/HTML. Keep all project deployments independent.
5. Compare reference and output motion over aligned windows, typically 0.2 s; 15 dB is a source calibration, not universal. Check duration, geometry, appearance, identity, sync, and real rendered frames. Empty/invalid comparisons fail. Synthetic tests are not export fidelity evidence.
CLI: `python3 scripts/design_to_motion.py storyboard.json` compiles; add `--frame 15` to sample. The input uses version 1, fps, canvas width/height, token-ID to hex mapping, asset-ID to kind/digest mapping, and states with frame plus layers (id, x, y, width, height, opacity, and exactly one asset or token). Use synthetic fixtures in tests/test_design_to_motion.py.

## Offline import V2
Run `python -m scripts.design_import manifest.json`. Save the output outside the repository; its storyboard field can be passed to compile_storyboard. Use --storyboard-only for direct compiler CLI input; keep the full provenance output alongside it. The manifest has version=1, fps and states containing frame, kind (svg or figma), file (sibling basename), optional mapping from original ID to stable layer ID, and node for Figma.
Figma input is the saved REST file-nodes response, geometry=paths, with selected FRAME and direct solid rectangular children. SVG input supports plain rectangles and unstyled groups with numeric coordinates, opacity and hex fills. Explicit data-token binds shared styles; different IDs remain distinct. Reject unsupported visual features rather than approximating them. Sources remain local; output records SHA-256 per state. No live API, arbitrary HTML, paths, text, complex vectors, gradients, transforms or render adapter in this version. See synthetic tests for examples. Reference schema: Figma REST developer documentation, File node types and File endpoints.

Reference: HeyGen HyperFrames, repository heygen-com/hyperframes (Figma workflow, Apache-2.0). Original implementation here; no upstream runtime or proprietary assets bundled.
