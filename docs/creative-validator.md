# Creative Motion Validator — interchange schema 1

Run `python3 hypervideira.py creative-validate examples/creative-project.json`.
The example is synthetic; no media files are bundled. Exit 0 means STRUCTURE_PASS, exit 1 means NO-GO. This command never renders, resolves asset paths, reads asset contents, runs embedded commands, uses the network or approves release.

Required fields are exactly those in the example. Frame intervals are integer, half-open [start,end). Scene times are absolute, contiguous and cover the project; all layer, audio and caption times and camera frames are scene-relative. Camera x/y are project pixel offsets; zoom is a positive scale. Layer array order is back to front. Captions use a single non-overlapping ordered track. Audio may overlap for mixing. Asset kinds are image, video, audio, character, background; IDs are case-sensitive and unique within their collection, layer IDs within each scene. Asset paths are portable relative ASCII paths only; no URLs, traversal, backslashes or reserved Windows device names. License is a declaration, not proof.

Limits: 1 MiB JSON, 1–60 fps, 16–4096 pixels per dimension, max one hour and 216000 frames, 2000 assets, 1000 scenes, 128 layers per scene, 1000 camera keys, audio cues and captions per scene, 100 reported errors. Unknown fields and unsupported versions fail closed. Duplicate JSON keys and non-finite literals fail.

This is a proposed minimal shared interchange format, not a confirmed native format of any editor. Adapters must map actual existing formats without losing original data; preserve unsupported features in the original source and reject lossy export. Do not pass paths to a renderer without resolving against a trusted root and verifying symlinks, file types, rights and resource budgets. No media contents, real sync, voice quality, approval, actual render or interoperability have been verified by this command. Perform separate evidence-based QA.
