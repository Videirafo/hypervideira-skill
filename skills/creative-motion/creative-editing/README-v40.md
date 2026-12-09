# Creative Editing V31–V40
## Runtime
Piper 1.9.0 (GPL-3.0-or-later, published 2026-12-03; https://pypi.org/project/piper-tts/1.9.0/) was selected for isolated research, with optional alignment support (https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/ALIGNMENTS.md). Two isolated venvs created; first executable resolved outside allowed roots; second pip installation failed a SHA-256 check. No hash override, no global install, no model download, no neural inference. Candidate model cards: edresson low (dataset CC BY 4.0) and faber medium (dataset CC0 at reviewed revision 4ddc3e5). Model rights and attribution require review independently. Experimental Piper synthesis alignments are not forced alignment of arbitrary audio. 
## Implemented
- V34–V36 dual-v40 stage reuses two independent original procedural skinned rigs and facial morph targets, with shared camera, alternating speaker and bounded motion. Reset local x/rotation before IK to avoid converging feet; wider camera avoids clipped arms. Mouth input derives from clean synthesized speech amplitude, not phonemes. 
- V37 authored frame-indexed foley cues, continuous original music and stereo mix; not collision detection.
- V38 import_audio_plan maps preview-editor seconds into review-only frame intervals; media bytes/rights/digests unresolved and no actual renderer binding claimed.
- V39 job_manifest records revision, input digests, worker, zero cost ceiling and target; no remote dispatch.
- V40 six-second two-actor video with two eSpeak NG utterances, native 360x640/12fps, two shots and 3 sound events. Run from repo root:
```sh
python3 -B -m scripts.creative_editing_v40 /path/to/three-package /path/to/new-output --sandbox-user nobody --preview-size
python3 -B -m unittest scripts.test_creative_editing_v40 scripts.test_creative_editing_v30 scripts.test_creative_editing_v20 scripts.test_creative_editing_v10
```
Omit --preview-size for attempted native 1080x1920; 6s combined render exceeded 120s call budget. First uncorrected 3s native shot was recovered and technically verified; do not use as final approved output. Corrected 6s preview SHA-256 c7d7b616e0c755b99b6ed8affa1982357f3ad6166400b784d836ac648ea7af55, technical pass, no warnings/errors. Two stills reviewed after correction; listening/whole sequence/acting quality not approved. Earlier 3s native proof SHA-256 08e2a1830e85e427557d0bbfbc2bdc3940736558e4c4989072e912b15fc36782. 
No neural voice, automatic phoneme alignment, distributed execution, commercial release or full native corrected 30s movie claimed. Artifacts stored outside Git, no private media published. 
