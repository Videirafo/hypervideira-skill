import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from scripts.intelligence_lab_v24 import mouth_track,dashboard,agent_draft
from scripts.intelligence_lab_v16 import Knowledge
class V24(unittest.TestCase):
    def test_morphs(self):
        t=mouth_track([{"start":0,"end":.5,"value":"D"},{"start":.5,"end":1,"value":"F"}],1,24)
        self.assertEqual(len(t["frames"]),24)
        self.assertGreater(t["frames"][10]["morphs"][0],.8)
        self.assertGreater(t["frames"][22]["morphs"][2],.6)
        self.assertIn("not_phone_alignment",t["method"])
    def test_bad_cues(self):
        for x in ([{"start":0,"end":2,"value":"X"}],[{"start":0,"end":.5,"value":"BAD"}]):
            with self.assertRaises(ValueError):mouth_track(x,1)
    def test_dashboard_escapes(self):
        s=dashboard([{"module":"<script>","status":"ready","detail":"<img src=x>"}])
        self.assertIn("&lt;script&gt;",s);self.assertNotIn("<img src=x>",s)
    def test_failed_agent_persisted(self):
        with tempfile.TemporaryDirectory() as t:
            db=Path(t)/"lab.sqlite"
            with patch("urllib.request.OpenerDirector.open",side_effect=TimeoutError):
                result=agent_draft(db,"demo","director","test",8081,"model")
            self.assertEqual(result["state"],"MODEL_UNAVAILABLE")
            with Knowledge(db) as k:self.assertEqual(k.db.execute("SELECT state FROM tasks").fetchone()[0],"MODEL_UNAVAILABLE")
if __name__=="__main__":unittest.main()
