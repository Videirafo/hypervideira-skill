import tempfile
import unittest
import shutil
import subprocess
from pathlib import Path
from scripts.media_quality import audit,visual_metrics,audio_metrics,W,H,RATE


class MediaQualityTests(unittest.TestCase):
    def test_visual_indicators(self):
        a=bytes([50])*(W*H);b=bytes([150])*(W*H)
        self.assertEqual(visual_metrics(a*9)["longest_low_motion_seconds"],2)
        self.assertEqual(visual_metrics(bytes(W*H)*4)["black_fraction"],1)
        self.assertEqual(visual_metrics(a+b+a)["longest_low_motion_seconds"],0)

    def test_audio_indicators(self):
        self.assertEqual(audio_metrics(bytes(RATE*2))["silence_fraction"],1)
        self.assertEqual(audio_metrics(bytes([255,127])*RATE)["near_full_scale_fraction"],1)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"local media tools optional")
    def test_real_audio_video_and_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"test.mp4"
            subprocess.run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i",
                "testsrc2=size=160x96:rate=12:duration=2","-f","lavfi","-i",
                "sine=frequency=440:sample_rate=48000:duration=2","-c:v","libx264",
                "-threads","2","-pix_fmt","yuv420p","-c:a","aac",str(path)],
                check=True,capture_output=True,timeout=30)
            expected=dict(width=160,height=96,fps=12,frames=24,audio=True,motion=True)
            report=audit(path,expected)
            self.assertTrue(report["technical_pass"])
            self.assertEqual(report["decision"],"REVIEW_REQUIRED")
            self.assertFalse(report["publication_authorized"])
            self.assertEqual(report["media"]["frames"],24)
            self.assertIsNotNone(report["audio"])
            self.assertEqual(audit(path,dict(expected,audio=False))["decision"],"NO-GO")
            self.assertIn("frame_count_mismatch",audit(path,dict(expected,frames=23))["errors"])

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"local media tools optional")
    def test_real_silent_frozen_fixture(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"static.mp4"
            subprocess.run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i",
                "color=black:size=160x96:rate=12:duration=3","-f","lavfi","-i",
                "anullsrc=r=48000:cl=mono","-t","3","-c:v","libx264","-threads","2",
                "-pix_fmt","yuv420p","-c:a","aac",str(path)],check=True,capture_output=True,timeout=30)
            r=audit(path,dict(width=160,height=96,fps=12,frames=36,audio=True,motion=True))
            self.assertIn("effectively_silent_audio",r["errors"])
            self.assertIn("possible_frozen_sequence",r["warnings"])
            self.assertIn("dark_sequence_review",r["warnings"])
