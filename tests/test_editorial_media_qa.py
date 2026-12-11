import unittest
from scripts.editorial_media_qa import measure

class MediaQATests(unittest.TestCase):
    def fixture(self):
        return {"streams":[{"codec_type":"video","codec_name":"h264","width":1080,"height":1920,
                            "avg_frame_rate":"24/1","nb_read_frames":"144"},
                           {"codec_type":"audio","codec_name":"aac"}],"format":{"duration":"6.0"}}
    def test_technical_only(self):
        a=measure(self.fixture(),"Summary:\n I: -16.6 LUFS\n Peak: -2.0 dBFS",1080,1920,24,144)
        self.assertEqual(a["status"],"TECHNICAL_PASS")
        self.assertEqual(a["publication"],"not_authorized")
        self.assertEqual(a["listening_approval"],"pending")
    def test_duration_and_peak(self):
        m=self.fixture();m["format"]["duration"]="6.1"
        a=measure(m,"Summary:\n I: -16 LUFS\n Peak: 0.0 dBFS",1080,1920,24,144)
        self.assertIn("duration_mismatch",a["blockers"])
        self.assertIn("true_peak_outside_target",a["blockers"])
    def test_missing_evidence(self):
        a=measure({"streams":[],"format":{}},"",1080,1920,24,144)
        self.assertEqual(a["status"],"NO-GO")
        self.assertIsNone(a["integrated_lufs"])
    def test_frame_mismatch(self):
        a=measure(self.fixture(),"Summary:\n I: -16 LUFS\n Peak: -2 dBFS",1080,1920,24,145)
        self.assertIn("video_metadata_mismatch",a["blockers"])