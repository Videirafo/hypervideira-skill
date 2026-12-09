import unittest,tempfile,json
from pathlib import Path
from scripts.intelligence_lab_v56 import capture_meta,EXTRA
class V56(unittest.TestCase):
 def test_capture(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/"capture.json";a={"schema":"videira.capture/1","authorization":"operator_attested","frames":[{"timestamp_ms":0,"body":[],"blendshapes":{"jawOpen":.5}},{"timestamp_ms":100,"body":[],"blendshapes":{"jawOpen":.7}}]}
   p.write_text(json.dumps(a));self.assertEqual(len(capture_meta(p)["frames"]),2)
   a["frames"][1]["timestamp_ms"]=0;p.write_text(json.dumps(a))
   with self.assertRaises(ValueError):capture_meta(p)
 def test_unapproved(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/"capture.json";p.write_text(json.dumps({"schema":"videira.capture/1","authorization":"missing","frames":[{}]}))
   with self.assertRaises(ValueError):capture_meta(p)
 def test_catalog_pins(self):
  for digest,*_ in EXTRA.values():self.assertEqual(len(digest),64);int(digest,16)
if __name__=="__main__":unittest.main()
