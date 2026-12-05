from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import wave

from scripts.editorial_render import render, local_media
def fixture():
    return {"schema": 1, "fps": 24, "durationFrames": 48,
            "assets": [{"id": "v", "kind": "video", "durationFrames": 72},
                       {"id": "a", "kind": "audio", "durationFrames": 60}],
            "videoCuts": [{"asset": "v", "start": 0, "end": 24, "sourceStart": 0},
                          {"asset": "v", "start": 24, "end": 48, "sourceStart": 36}],
            "dialogue": [{"asset": "a", "speaker": "one", "start": 12,
                          "end": 32, "sourceStart": 4}]}

class EditorialRenderTests(unittest.TestCase):
    def test_path_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                local_media(Path(tmp), "../secret.mp4", "video")

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),
                         "optional FFmpeg tools unavailable")
    def test_real_synthetic_edit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            video, voice, output = root/"test.mp4", root/"voice.wav", root/"out.mp4"
            subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-f", "lavfi",
                            "-i", "color=c=blue:s=64x64:r=24:d=3", "-c:v", "libx264",
                            "-threads", "2", "-pix_fmt", "yuv420p", str(video)],
                           capture_output=True, check=True, timeout=30)
            with wave.open(str(voice), "wb") as f:
                f.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
                f.writeframes(b"\x01\x00" * 120000)
            plan = fixture()
            plan.update(width=64, height=64)
            plan["assets"][0]["path"] = video.name
            plan["assets"][1]["path"] = voice.name
            info = render(plan, root, output)
            self.assertTrue(output.is_file())
            self.assertTrue(info["mediaVerified"])
            self.assertEqual(info["frames"], 48)
            self.assertFalse(info["editorialReviewPassed"])
            self.assertEqual(len(info["sha256"]), 64)
            with self.assertRaises(ValueError):
                render(plan, root, output)
