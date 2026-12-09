# Intelligence Lab V57–V64 — experimental dual-actor studio

Built on V56; no production deployment or paid services. Local Three.js runtime, pinned RobotExpressive CC0, CesiumMan CC BY 4.0 (Cesium; trademark excluded), WaterBottle CC0 (Microsoft), local MediaPipe captures, Kokoro voices and Rhubarb.

V57: analytic two-bone arm IK, target clamping and length constraints, visibility-gated source joints. Six candidate body segments inherited from V56. No full-body IK, finger or foot-lock solver.
V58: export all 52 MediaPipe categories (including neutral) with observed flags; robot has only three approximate morphs. Exact native names may be mapped by the adapter, but a 52-target face rig is not demonstrated.
V59: authorized multi-view reference receipt API (unique view labels and SHA-256). Retain V56 front surface mesh; no closed 3D reconstruction from multiple views has been run.
V60: GLB library loaded from the V56 pinned catalog. Human model can be toggled with native animation; bottle is a static prop. Preserve licenses and attribution.
V61: fixed-step Verlet strand with constraint and proxy contact, plus prior sphere physics. No complete cloth/hair or inter-character collision.
V62: separate Rhubarb mouth-cue tracks extracted from clean voice clips, shifted onto the dialogue timeline; approximate jaw opening through the robot's Surprised morph. Not PT-BR phoneme-specific alignment.
V63: native 1080x1920, 30 FPS, 150-frame five-second benchmark. Keep the two-actor preview distinct from V48's 30-second single-actor showcase.
V64: local evidence bundle and native compatibility adapters; no full scene round-trip or autonomous dispatch.

Run from repo root:
`python -m scripts.intelligence_lab_v64 serve --asset /private/RobotExpressive.glb --capture /private/capture-face.json --body /private/capture-body.json --three /private/node_modules/three --library /private/library --mouth /private/mouth.json --port 8878`

Mouth JSON: array of two objects each with actor and cues (start,end,value, absolute seconds, bounded to five seconds). Use clean audio and authorized local source footage. The server binds loopback only. Captures and models remain outside Git. Open http://127.0.0.1:8878 on the host. Head scaling, capture strength, camera, objects, strand physics, and human preview can be changed. The editor exports settings, not rendered media. 

`python -m scripts.project_v64 face --input /private/capture-face.json --output /private/job/face-channels.json`
`python -m scripts.project_v64 bundle --input /private/job --output /private/job/project.json`
The bundle checks exact media digest, 150-frame timeline, face categories and native adapter outputs. It does not transfer original rig into either editor or certify rights. Never publish without review.

Unit tests: `python -m unittest discover -s tests -p 'test_intelligence_lab_v*.py'`.
