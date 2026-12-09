# Intelligence Lab V65–V72 — experimental upgrade

Preserve V64. V65 implements four two-bone chains on the licensed CesiumMan model (arms and legs), visibility gates, reach clamping, and an approximate floor-height correction; no finger IK, full-body solver or stable foot locking. V66 audits GLB morph target names against 52 MediaPipe categories (51 deformation channels plus neutral). Does not establish real facial deformation quality; a licensed human face rig is still required. FaceCap is an upstream Three.js example credited to Face Cap but its asset-specific license must be clarified; do not assume the library MIT license applies. V67: Hunyuan3D-2mv is a candidate, not installed; review model license and verified GPU resources before inference. V68: native glTF PBR materials, procedural ground bump and cloth material; no realistic skin/hair asset. V69: 99-node Verlet cloth grid against a fixed proxy sphere; no full garment fitting, self collision or dynamic human body contact. V70: retain separate Rhubarb cues, not phoneme-specific alignment. MFA Portuguese acoustic model and Brazilian dictionary are candidates; install independently and verify actual alignment using the existing V16 adapter. V71: native five-second 1080x1920 / 30 FPS offline preview with two talking robots and optional human. V72: loopback studio with JSON parameter import/export and browser WebM capture including dialogue. Browser recording is real-time, not guaranteed 30 FPS or precise duration; validate output separately. Production round-trip across editors not implemented.

Run from repository root:
`python -m scripts.intelligence_lab_v72 serve --asset /private/RobotExpressive.glb --capture /private/capture-face.json --body /private/capture-body.json --three /private/node_modules/three --library /private/library --mouth /private/mouth.json --audio /private/dialogue.wav --port 8879`

Open http://127.0.0.1:8879. Import only local settings JSON with schema videira.studio-v72/1, amount 0..1, head .8..1.2, camera wide/close/orbit, physics/human booleans, publication_authorized false. Export settings or record preview using the buttons. Use the prior V64 library and authorized captures; preserve attribution and private data.

`python -m scripts.gates_v72 morphs --asset /private/human.glb --source /private/face-channels.json --output /private/morph-audit.json`
`python -m scripts.gates_v72 preflight --output /private/preflight.json`
`python -m unittest discover -s tests -p 'test_intelligence_lab_v*.py'`

Sources: https://github.com/Tencent-Hunyuan/Hunyuan3D-2 ; https://huggingface.co/MontrealCorpusTools/portuguese_mfa ; https://mfa-models.readthedocs.io/en/latest/ ; https://github.com/mrdoob/three.js/issues/23089 .
