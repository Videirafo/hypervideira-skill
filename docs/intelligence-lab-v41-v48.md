# Intelligence Lab V41–V48

The 30-second showcase uses RobotExpressive by Tomás Laulhé (Quaternius), modified by Don McCurdy, CC0 1.0, from Three.js r180. Source: https://github.com/mrdoob/three.js/tree/r180/examples/models/gltf/RobotExpressive . Pin the GLB SHA-256 checked in intelligence_lab_v48.py. Keep its license README locally. Do not confuse this stylized licensed model with a personalized human likeness.

From repository root, using the existing private Kokoro environment:
- `python -m scripts.intelligence_lab_v48 inspect /private/RobotExpressive.glb`
- `python -m scripts.intelligence_lab_v48 prepare /private/new-job --asset /private/RobotExpressive.glb --model /private/kokoro.onnx --bank /private/voices.bin`
- Copy stage_v48.mjs and render_cinema_v48.mjs to existing private runtime with Three.js 0.180.0 and Puppeteer Core 24.10.2.
- `node render_cinema_v48.mjs /private/new-job/plan.json /private/RobotExpressive.glb /private/new-job/frames /path/chrome`
- `python -m scripts.intelligence_lab_v48 finish /private/new-job`

Native 1080x1920, 30 FPS, six fixed 5-second slots; animated rig, procedural stage, three camera profiles, particles and screen-space vignette. Six neural voice clips and synthesized original musical bed; no claimed phonetic synchronization with robot. JPEG intermediates explicitly converted to limited-range YUV420p. Keep source frames, model files and outputs outside Git. Artistic/listening/rights review remains separate from technical QA.

V42: `python -m scripts.capture_v48 profile --input /private/authorized-reference.png --approve-source --head-width 1.05 --output /private/face-profile.json` records manual artist sliders and reference hash; it does not reconstruct or verify a likeness, or apply this profile to the GLB.

V43–44: optional isolated MediaPipe 0.10.21 runtime, with official pose_landmarker_lite.task and face_landmarker.task version 1. See https://developers.google.com/edge/mediapipe/solutions/vision/pose_landmarker and https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker . Use only local authorized media. `python -m scripts.capture_v48 capture --input /private/authorized.mp4 --pose /private/pose_landmarker_lite.task --face /private/face_landmarker.task --approve-source --seconds 10 --fps 10 --output /private/capture.json`. Produces pose world landmarks and facial blendshape scores at sampled timestamps, not motion retargeting or identity recognition. Keep data private; no camera activation or remote upload. Model provenance and commercial use require independent review.

V48: copy editor_v48.html beside plan.json and cinema-v48.mp4; open in browser, load plan.json, scrub the preview, edit shot text/animation/camera/color, reorder shots and export draft. The old preview does not change until rerender. Pass `--plan /private/videira-v48-draft.json` to prepare for a new job. No production integration or publishing. Run tests via `python -m unittest discover -s tests -p 'test_intelligence_lab_v*.py'`.

