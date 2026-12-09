import json,struct,tempfile,unittest
from pathlib import Path
from scripts.gates_v72 import morph_inventory,preflight
class V72(unittest.TestCase):
 def test_morph_gate(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t); names=["_neutral"]+[f"c{i}" for i in range(51)]
   (p/"face.json").write_text(json.dumps({"channels":names}))
   g={"meshes":[{"extras":{"targetNames":["c0","c1"]},"primitives":[{"targets":[{},{}]}]}]}
   b=json.dumps(g).encode();b+=b" "*((-len(b))%4)
   (p/"a.glb").write_bytes(struct.pack("<4sII",b"glTF",2,20+len(b))+struct.pack("<I4s",len(b),b"JSON")+b)
   a=morph_inventory(p/"a.glb",p/"face.json");self.assertEqual(len(a["matched"]),2);self.assertFalse(a["coverage_complete"]);self.assertEqual(len(a["missing"]),49)
 def test_preflight(self):
  a=preflight();self.assertEqual(a["neural_reconstruction"],"NOT_RUN");self.assertFalse(a["publication_authorized"])
if __name__=="__main__":unittest.main()
