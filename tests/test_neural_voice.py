import hashlib
import json
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch
from scripts.neural_voice import compile_plan,validate_model,synthesize,RATE,resolve_piper


def plan():
    return {"language":"pt-BR","fps":12,"frames":24,"pronunciation":{"IA":"i a"},
            "segments":[{"start":0,"end":12,"text":"A IA fala.","delivery":"calm"},
                        {"start":15,"end":24,"text":"Vamos.","delivery":"energetic"}]}


def fixture(root,p):
    model=root/"voice.onnx";config=root/"voice.json"
    model.write_bytes(b"synthetic fixture, not a real model")
    config.write_text(json.dumps({"language":{"code":"pt_BR"}}))
    p["model"]={"engine":"piper","language":"pt-BR","version":"fixture",
                "file":model.name,"config":config.name,
                "sha256":hashlib.sha256(model.read_bytes()).hexdigest(),
                "config_sha256":hashlib.sha256(config.read_bytes()).hexdigest(),
                "rights_ok":True,"offline_reviewed":True,"cost_cents":0}
    return p


class NeuralVoiceTests(unittest.TestCase):
    def test_direction_and_pronunciation(self):
        fps,frames,s=compile_plan(plan())
        self.assertEqual((fps,frames),(12,24))
        self.assertEqual(s[0]["text"],"A i a fala.")
        self.assertGreater(s[0]["length_scale"],s[1]["length_scale"])

    def test_overlap_rejected(self):
        p=plan();p["segments"][1]["start"]=10
        with self.assertRaises(ValueError):
            compile_plan(p)

    def test_asset_digest_and_approval(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);p=fixture(root,plan())
            validate_model(p,root)
            p["model"]["rights_ok"]=False
            with self.assertRaises(ValueError):validate_model(p,root)
            p["model"]["rights_ok"]=True
            (root/"voice.onnx").write_bytes(b"changed")
            with self.assertRaises(ValueError):validate_model(p,root)

    def test_explicit_runtime_path(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"piper"
            path.write_text("fixture, not executed")
            path.chmod(0o700)
            self.assertEqual(resolve_piper(path),str(path.resolve()))
            for bad in (Path("piper"),Path(folder)/"missing"/"piper",Path(folder)/"other"):
                with self.assertRaises(ValueError):resolve_piper(bad)

    def test_missing_runtime_fails_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);p=fixture(root,plan())
            with patch("scripts.neural_voice.shutil.which",return_value=None):
                with self.assertRaises(ValueError):synthesize(p,root,root/"out.wav")
            self.assertFalse((root/"out.wav").exists())

    def test_fixture_adapter_and_exact_silence(self):
        def fake(args,deadline,stdin=None):
            path=Path(args[args.index("--output-file")+1] if "--output-file" in args else args[-1])
            with wave.open(str(path),"wb") as f:
                f.setparams((1,2,RATE,0,"NONE","not compressed"))
                f.writeframes(bytes([0,32])*(RATE//2))
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);p=fixture(root,plan())
            with patch("scripts.neural_voice.shutil.which",side_effect=lambda x:x),patch("scripts.neural_voice.execute",side_effect=fake):
                report=synthesize(p,root,root/"out.wav")
            self.assertFalse(report["listening_approved"])
            self.assertFalse(report["phonemes_aligned"])
            self.assertEqual(report["segments"][0]["end"],6)
            with wave.open(str(root/"out.wav"),"rb") as f:
                self.assertEqual(f.getnframes(),RATE*2)
                f.setpos(RATE//2)
                self.assertEqual(f.readframes(RATE//2),bytes(RATE))
