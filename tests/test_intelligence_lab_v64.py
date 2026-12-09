import unittest,json,tempfile
from pathlib import Path
from scripts.intelligence_lab_v64 import validate_mouth
from scripts.project_v64 import face_channels,references
class V64(unittest.TestCase):
 def test_mouth(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/"a.json";a=[{"actor":i,"cues":[{"start":i*2,"end":i*2+1,"value":"A"}]} for i in range(2)]
   p.write_text(json.dumps(a));self.assertEqual(len(validate_mouth(p)),2)
   a[0]["cues"].append({"start":.5,"end":.8,"value":"D"});p.write_text(json.dumps(a))
   with self.assertRaises(ValueError):validate_mouth(p)
 def test_face_preservation(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/"a.json";b={f"c{i}":i/52 for i in range(52)}
   p.write_text(json.dumps({"schema":"videira.capture/1","authorization":"operator_attested","frames":[{"timestamp_ms":0,"body":[],"blendshapes":b}]}))
   r=face_channels(p);self.assertEqual(r["frames"][0]["weights"],b);self.assertEqual(len(r["channels"]),52)
 def test_reference_gate(self):
  with self.assertRaises(ValueError):references([],False)
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/"a.png";p.write_bytes(b"fixture")
   self.assertEqual(references([("front",p)],True)["reconstruction"],"NOT_RUN")
   with self.assertRaises(ValueError):references([("front",p),("left",p)],True)
if __name__=="__main__":unittest.main()
