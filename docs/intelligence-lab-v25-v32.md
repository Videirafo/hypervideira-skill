# Intelligence Lab V25–V32 experimental cinematic preview

Original procedural stylized character, three five-second scenes, 540×960 at 12 FPS. Existing pro stage supplies skinned limbs, IK, secondary motion, facial morphs, wardrobe and three environments. No claim of photorealism. An approved manual reference receipt binds an image hash; it does not reconstruct a likeness. No reference image is needed for this original demo.

Use reviewed local Kokoro ONNX model and voices, FFmpeg/ffprobe, Rhubarb, Python 3.11+ and Three.js 0.180.0 / Puppeteer Core 24.10.2 in a private runtime. No external inference. Install the reviewed versions separately. Render with Chrome sandbox intact.

1. From repository root, run `python -m scripts.cinema_pipeline_v32 prepare /private/new-job --model /local/kokoro.onnx --bank /local/voices.bin --rhubarb /local/rhubarb` in the Kokoro environment. Produces a plan, voice clips, acoustic morphs, original synthesized score and effects, stereo mix and captions. Emotion labels indicate pacing and directed text, not validated emotional speech synthesis.
2. Copy `scripts/render_cinema_v32.mjs` and `scripts/studio_3d_pro.mjs` beside the existing private node_modules. Run `node render_cinema_v32.mjs /private/new-job/plan.json /private/new-job/face-track.json /private/new-job/frames /path/chrome`.
3. Run `python -m scripts.cinema_pipeline_v32 finish /private/new-job`. Checks frame hashes and media quality. Output is a preview; artistic, listening, pronunciation, rights and publication review remain separate.

V32 director is deterministic and bounded, not an autonomous LLM. V24 model adapter remains optional. Keep all generated media, local reference images and model weights outside Git. Preserve prior releases and never publish automatically.
