import unittest
from scripts.creative_editing_v40 import import_audio_plan,job_manifest,foley_events
class Tests(unittest.TestCase):
    def fixture(self):
        return {"schema":"audio-editor-preview/1","tracks":[{"name":"voice.wav","role":"voice","startSeconds":1.5,"durationSeconds":2.5,"gain":.7}]}
    def test_import(self):
        r=import_audio_plan(self.fixture())
        self.assertEqual((r["tracks"][0]["start"],r["tracks"][0]["end"]),(18,48))
        self.assertFalse(r["renderable"])
    def test_path(self):
        p=self.fixture();p["tracks"][0]["name"]="../private.wav"
        with self.assertRaises(ValueError):import_audio_plan(p)
    def test_job(self):
        r=job_manifest("a"*40,{"voice":"b"*64},"s24")
        self.assertFalse(r["dispatch"]);self.assertEqual(r["cost_ceiling_cents"],0)
        with self.assertRaises(ValueError):job_manifest("bad",{"voice":"b"*64},"s24")
    def test_foley(self):
        self.assertTrue(all(0<=e["frame"]<72 for e in foley_events()))
if __name__=="__main__":unittest.main()
