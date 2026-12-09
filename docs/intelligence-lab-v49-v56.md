# Intelligence Lab V49–V56 — local studio prototype

Use the existing Three.js 0.180.0 runtime and pinned RobotExpressive GLB, CC0, by Tomás Laulhé with Don McCurdy modifications. The editor loads two independent skinned clones and applies six candidate limb direction mappings, gated by visibility, and three approximate expression morphs. The source footage may be different for body and face; this is a composite experiment, not exact acting reproduction. Unobserved limbs remain at rest. No identity matching, reconstructed face, full-body IK or realistic collision-aware cloth/hair.

Run from repository root:
`python -m scripts.intelligence_lab_v56 serve --asset /private/RobotExpressive.glb --capture /private/capture-face.json --body /private/capture-body.json --three /private/node_modules/three --port 8877`

Loopback only. Source data must be locally authorized for research; the server has fixed routes and no upload or command endpoints. Use the V48 capture module to produce JSON, and keep recordings and landmarks outside Git. Use the slider to adjust head width, capture intensity, camera and sphere dynamics; export parameters. This is manual stylization, not reference-based reconstruction. Physics implements bounded fixed-step sphere gravity, floor and pair collisions, not character contact.

`python -m scripts.intelligence_lab_v56 catalog --asset /private/RobotExpressive.glb --library /private/library --output /private/catalog.json`

Optional library contains pinned CesiumMan (CC BY 4.0, Cesium, attribution required; no trademark rights) and WaterBottle (CC0, Microsoft). Preserve source LICENSE.md files, and independently review specific model metadata and rights before publication. Additional assets are cataloged, not rendered or rig-mapped in this release.

VMotion experimental adapter feat/cinema-v56-capture-adapter maps observed right-arm angle to the destination's scalar gesture and uses native RMS audio. MotionStudio can consume its existing 30 FPS audio timeline. Neither conversion preserves the full scene or multiple actors. Videira MCP was used to operate the isolated repo and remote Windows; autonomous dispatch and production integration are not implemented.

Tests: `python -m unittest discover -s tests -p 'test_intelligence_lab_v*.py'`. Browser/video tests are independent. Preserve QA and source hashes, distinguish technical pass from artistic approval. 
