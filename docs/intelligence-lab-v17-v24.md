# Intelligence Lab V17–V24 (experimental)

Use Python 3.11+ from repository root; private inputs/outputs outside Git. Install optional Faster-Whisper and local model with reviewed license, FFmpeg/ffprobe, and Rhubarb independently. No paid API, automatic model download, or automatic dispatch in this module.

- V17: `python -m scripts.intelligence_lab_v24 asr --input voice.wav --model /path/local-ct2-model --output asr.json`. Decode PCM through FFmpeg instead of relying on PyAV metadata API compatibility. Word times are ASR estimates, not phoneme alignment.
- V18: `python -m scripts.intelligence_lab_v24 mouth --input voice.wav --rhubarb /path/rhubarb --output mouth.json`. Extract acoustic mouth cues and map to open/smile/round morph weights. This recognizer is language-independent and the mapping approximate; do not label it as validated PT-BR forced phoneme alignment. V16's MFA adapter remains an optional separately gated route.
- V19: use original studio_3d.mjs and export_organic_glb.mjs with reviewed Three.js 0.180.0. GLB export, morph animation and visual inspection are distinct gates.
- V20: adapt ASR words (start/end/word) to the target caption contract after validation. Keep native project and assets private.
- V21: `python -m scripts.intelligence_lab_v24 agent --db /private/lab.sqlite --project demo --role director --query "plan a scene" --port 8081 --model LOCAL_MODEL --output draft.json`. Uses only loopback HTTP, reviewed memory, bounded model response, durable failure status and no dispatch. Actual model generation must be separately proven.
- V22: retain V16 policy and verified handoff; no automatic fleet execution. Require each worker permission, resource evidence, and explicit approval. Do not send private media or commercial work to Kaggle.
- V23: use existing WebGL preview and audiovisual audit; render with permitted local browser sandbox and original assets. Validate frame uniqueness, decodability, stream metadata, audio/caption timing and inspect actual output. A preview is not a production film.
- V24: `python -m scripts.intelligence_lab_v24 dashboard --input evidence.json --output dashboard.html`. Input is a list of objects with module/status/detail; never assume a gate from its name. Static evidence dashboard, not a remote-control service.

Run `python -m unittest discover -s tests -p "test_intelligence_lab_v*.py" -v`. Unit tests use synthetic fixtures; real media and device tests are independent. Keep source, render and rights evidence private. No production changes without separate review.

