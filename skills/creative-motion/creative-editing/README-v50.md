# Creative Editing V41–V50 — neural speech and resumable 3D film
## Reproducible local setup
Piper 1.9.0 installed in a separate Python 3.12 virtual environment with ONNX Runtime 1.32.0 and ONNX 1.23.2. Initial package hash mismatch was not bypassed; the complete wheel was fetched again and matched official SHA-256 4be8082097089185fcdc69b7b818413a0294522119d21e90dad511f6b7ab5dc9. Subsequent pip install passed.
Cadu and Faber medium models at https://huggingface.co/rhasspy/piper-voices revision 3aa81dc90fa03bbac332095ba85e1f705d495d13, verified against LFS SHA-256 and Git blob hashes for JSON/model cards. Model cards identify CC0 datasets, repository MIT metadata; commercial rights and attribution still require separate review. No model files or runtime wheels committed.
```sh
python3 -m venv --copies /path/to/runtime
/path/to/runtime/bin/python -m pip install --only-binary=:all: 'piper-tts[alignment]==1.9.0'
/path/to/runtime/bin/python -m scripts.creative_neural_v50 /path/to/models cadu "Teste de voz." /path/to/new.wav
python3 -B -m scripts.creative_story_v50 init /path/to/new-job /path/to/models /path/to/runtime/bin/python
python3 -B -m scripts.creative_story_v50 scene /path/to/job /path/to/three-package 0 --sandbox-user nobody
# Repeat indices 1 through 5; then:
python3 -B -m scripts.creative_story_v50 finalize /path/to/job
```
Piper synthesis-time sample counts cover exactly the generated WAV; this is not forced alignment of arbitrary recorded speech. Approximate Portuguese visemes sampled at frame centers, mapped to three existing facial morph targets. V50 dual stage uses independent rigs, profile differentiation, hair and woven-material presets, three environments and camera framing modes. A metallic sphere follows an authored wrist position; not physical grasping, collision or object dynamics. Geometry remains stylized rather than photorealistic.
V48 creative_editor_bridge_v50.py converts the existing editor JSON to native mix plan using local PCM16 mono 48kHz assets with digest and rights registry. Tested real two-voice 7s stereo mix. Visual editor is still separate, no fully integrated interactive video timeline.
V49 each scene rendered independently with persistent frame hashes and audio binding; resume verified for scene 0. Full-HD mode uses 1-second batches via Python init(...,width=1080,height=1920); one native 1080x1920, 12-frame segment tested with visemes (52238 triangles, 86 draw calls). Distributed dispatch not verified. Use only approved workers; do not bypass sandbox or quotas.
## Observed full film
30 seconds, 360 unique-in-segment frames at 12fps, native 360x640, two neural voices, six scenes, three environments, six chimes and original continuous music. QA technical pass, stereo AAC, no errors/warnings, no clipping, no black samples. SHA-256 4c553ac8d0a488d5c4146cc3b94d62411fd2af471dc1e733ea344d29edba1041. Six representative stills inspected; no full listening or artistic approval. Full-HD final movie and distributed execution remain open; no commercial publish. 
Tests: python3 -B -m unittest scripts.test_creative_neural_v50 scripts.test_creative_editing_v40 scripts.test_creative_editing_v30 scripts.test_creative_editing_v20 scripts.test_creative_editing_v10
