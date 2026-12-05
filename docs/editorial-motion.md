# Editorial Motion and Campaign Production

Use this playbook for an original advertisement, UGC, motion inserts, or editing several generated takes. It extends Creative Motion rather than replacing its existing renderer or scene contract.

## Campaign and identity
- Record audience, purchase occasion, one objection, verified offer, observable proof and confirmed CTA destination. Preserve the approved message across formats. Label fictional presenters and simulations; never imply invented testimonials or results.
- Establish a master portrait, full-body and turnaround references, clothing, accessories, product geometry, and per-character voice profile. Separate fixed identity traits from changes authorized for each scene. Store reviewed media privately with rights and hashes.
- Storyboard with shot, action, composition, camera, physical contact, expected audio and frame interval. Choose opening hook, proof and closing hold. Make each visual claim inspectable. Use a small number of references with explicit roles and order.
- For UGC select presenter to camera, unboxing, hands-only lifestyle, actual app demonstration, or continuation. Direct ordinary lighting, tangible interaction and natural speech. Put text overlays and actual screen captures into post-production. Keep provider-specific prompt adaptation optional.

## Editorial and assembly
- Inspect source duration, rotation, aspect ratio, video/audio streams and rights with local tools. Normalize edit decisions to the project frame rate; source in/out frames refer to the normalized source timeline, not native timecodes. Keep originals read-only.
- Separate video and dialogue decisions. Select the best gesture from one take and the best complete sentence from another when continuity permits; retain independent speaker tracks and their initial silence. Audio may cross a visual cut (J/L cuts). Use explicit intervals, prevent accidental dialogue overlap, and compare visible mouth movement against the final voice.
- For graphics choose a stable visual anchor, a change of focus and an adequate final hold. Prefer masking, match cuts, scale changes and annotations that clarify the subject. Observe reference motion in contact sheets and around transitions; use original execution instead of copying third-party media.
- Choose Remotion for frame-addressable React scenes, HyperFrames for timed HTML/CSS, SVG for layered vector assets and FFmpeg for normalization, composition and final encoding. Whisper may provide measured words/segments from the final edit; re-transcribe or remap captions after a cut. Inspect tool availability, licenses and cost before using these optional adapters.

## Contract and verification
The offline checker `python -m scripts.editorial_plan PLAN.json` checks an editorial cut list. Schema 1 contains fps, durationFrames, assets with id/kind/durationFrames, videoCuts and dialogue. Each cut or cue uses asset, start, end, sourceStart; dialogue also uses speaker. Intervals are half-open integer frames. Video covers the entire project; dialogue is independent and may cross visual cuts. The checker cannot determine whether lip sync, continuity, permissions, audio clarity or factual claims are correct. It does not render or execute assets.

For real exports, verify dimensions, FPS, decode, audio streams, duration and timing. Review selected frames before and after cuts, product details, identity, movement, readable holds, dialogue intelligibility, captions, safe areas, clipping and CTA. Record defects and exact revision; do not publish from a merely valid contract. Keep paid generation optional, never automatic.

### Local assembly adapter
Add even width/height and a relative path for each asset, then run `python -m scripts.editorial_render PLAN.json NEW.mp4`. The current adapter assembles dry cuts with aspect-preserving letterboxing and a separate mono 48 kHz dialogue timeline (silence elsewhere). It does not mix ambience/music, render captions, generate speech or support intentional dialogue overlaps. It checks frame count, FPS, codec, audio duration and full decoding, with resource caps and no overwrite. Technical verification does not approve the edit or media rights.

### Private reference library
Run `python -m scripts.media_library SOURCE NEW_OUTPUT` with optional PyAV and Pillow installed in an isolated environment. Outputs are JSON, a searchable offline HTML index and six timestamped frames per video, plus image previews. Source files remain unchanged. Keep the output private; metadata and sampled frames are not a full decode, semantic analysis, rights approval or editorial review. Review motion and speech at normal playback before adopting techniques.

### Transcript remapping
Export reviewed source transcript segments (audio asset ID, text and frame start/end at the project FPS) via `python -m scripts.editorial_captions PLAN.json SEGMENTS.json NEW.srt` or `.vtt`. Dialogue cuts remap the caption timeline; a cut through a segment is rejected for review. This does not perform speech recognition, prove timing or burn in captions; obtain and review actual transcription first.
