# Creative Studio P32–P40
P32: three_import_check.mjs imports the self-contained glTF with Three.js 0.180.0 and evaluates actual animation tracks in Node. This does not test WebGL rendering or Blender. Install Three.js in a private separate directory with pinned version and reviewed package integrity.
P33: portable_rig adds eyes, mouth and an expression clip; rigid node scales, not deformable face meshes.
P34: rig_ik.solve implements planar two-bone IK with reach clamping; use for independently authored poses. No automatic retargeting, foot-locking, full-body 3D IK or integration into glTF clips yet.
P35/P36: glTF studio, forest, city scenes and three punctual lights via KHR_lights_punctual, PBR primitive materials. No verified shadows or cinematic quality.
P37: sound_design supports optional channels=2, equal-power pan (-1..1) per mono effect/bed, centered narration and common ducking/peak protection. The QA checks final channel count; mono downmix metrics are not per-channel clipping certification or binaural spatial audio.
P38: examples/scene-editor.html edits selected scene environment, title, zoom and first effect pan, downloads JSON; no server/upload. Existing video is a reference, not a live render. The Python renderer validates the whole plan; changing environment may invalidate weather or other settings.
P39: explicit CLI preview action permits a digest-bound but unreviewed narration only for private review. The normal render action still requires listening approval. Preview output remains publication_authorized=false and preview_only=true. The supplied approved_voice_sha256 field binds the file digest in both modes; a digest alone is not listening approval. Never use a preview as a release artifact. Original neural adapter and actual voice review remain separate. P40: tests and artifact QA do not authorize release. Human review, device tests and real production integration remain gated.

    python3 -m scripts.portable_rig scene.gltf --environment forest
    node scripts/three_import_check.mjs PRIVATE_THREE_PACKAGE_DIR scene.gltf
    python3 -m scripts.creative_studio preview plan.json NEW_PRIVATE_PREVIEW_DIR

Keep private project files, narration, runtime installs and generated assets outside the public repository.
