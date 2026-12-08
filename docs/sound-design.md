# Offline voice and sound design

Use the existing Creative Motion scene contract and local renderer. Record narration direction, pronunciations, emotional beats, pauses and intended pace in Brazilian Portuguese. Prefer an authorized human recording or a locally installed, reviewed TTS model; verify model and voice rights, cost, hardware and real listening quality before adopting. Do not clone voices without permission. No TTS engine is installed or invoked by this module. A review flag is a human attestation, not machine evidence of naturalness.

Prepare mono PCM16 WAV at 48 kHz. Use a frame-indexed mix plan with fps (integer 1–60), frames (up to 60 seconds), tracks (up to 12), events (up to 120). Tracks contain role voice/music/ambience, relative path, start frame, linear gain 0–1, rights_ok. Voice also requires language pt-BR and listening_approved. Trim recordings before import; reject overlapping voice, missing rights, path escapes and sounds exceeding the timeline. Events contain kind cut/step/whoosh/impact/wind/pulse, frame and optional gain. Original synthesized effects are stylized approximations, not recordings of physical objects. Avoid duplicate events and preserve timing. Narration amplitude drives smoothed ducking of other buses; global peak attenuation prevents PCM clipping but is not an LUFS or true-peak mastering measurement. Music must be separately authorized, no bundled music.

    python3 scripts/sound_design.py plan.json mixed.wav

Example plan (synthetic foley only):
    {"fps":12,"frames":120,"events":[{"kind":"cut","frame":0},{"kind":"step","frame":24},{"kind":"impact","frame":72}]}

Use the resulting WAV as the existing design_av.py --audio input for reviewed storyboard export. Do not change historical SVG-only HTML playback: its embedded Web Audio cut drum and no external audio rule remain intact. The WAV mixer is optional for approved separate MP4 export. Inspect sound timing, naturalness, pronunciation, noise, dynamics, mobile playback, and final audiovisual sync by listening to the real render. Audio technical checks alone cannot approve voice quality. Keep real recordings and private plans outside the public repository.
