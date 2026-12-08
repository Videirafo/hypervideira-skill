# Video engine selection
An offline, advisory gate for Creative Motion. Select the production method before selecting a provider. Original SVG-only historical shorts must remain SVG-only at the generation stage; FFmpeg may separately package approved frames. Do not silently replace deterministic drawings with generative clips.

| Task | Candidate methods |
| --- | --- |
| Vector cartoon | SVG |
| Programmatic motion graphics | SVG, Remotion |
| Articulated 3D and physical camera | Blender |
| Text/image-to-video exploration | Wan, LTX |
| Encode, mux, mix, subtitles | FFmpeg |

Independent official reference titles (not an inventory of any third-party catalog). Keep direct source links in the private review manifest under the existing public URL policy:
- Wan2.1 official repository and README — upstream documents a T2V-1.3B configuration requiring 8.19 GB VRAM; this is not a guarantee for other variants or devices.
- Lightricks LTX-Video official repository — version-specific weights, hardware and licensing must be reviewed.
- Remotion License & Pricing documentation — eligibility for free use depends on applicable terms.
- Blender official documentation — original 3D authoring and rendering.
- FFmpeg official documentation — media processing.

Record exact tool/model version, source URL, model and asset licenses, supported capabilities, offline/remote data path, installed runtime, measured device capacity and an actual representative benchmark. Do not infer GPU memory from phone RAM, or assume a free trial or open weights mean free commercial production. For hosted providers require explicit data-transfer authorization and a verified maximum cost before selection. Avoid hidden provider fallbacks, installations, downloads, uploads and API calls. No new services or spending are implied.

Use scripts/video_engine.py with a JSON manifest: task (historical-svg, vector, motion, 3d, generative, export), budget_cents (nonnegative integer, default 0), allow_remote (boolean, default false), engines (list of unique candidate IDs). Each record supplies id, version, mode (local/remote), cost_cents (maximum incremental spend for this job), and four booleans: available, license_ok, hardware_ok, benchmark_ok. The evidence flags are attestations supplied by a reviewer, not automatically proven by the checker. Unknown or missing evidence blocks; report rejected candidates and reasons. Selection is advisory only. Sort eligible candidates by local execution, cost and task preference. No automatic execution or provider failover.

    python3 scripts/video_engine.py manifest.json

Keep the manifest private for actual devices and commercial projects. Run representative short render, inspect first/middle/last frames, sound intelligibility and sync, preserve identities and compare with approved reference. Reassess after changing model, version, hardware or cost; keep the existing production system unchanged until homologation.
