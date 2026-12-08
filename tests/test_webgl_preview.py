import unittest
import tempfile
from pathlib import Path
from scripts.webgl_preview import render_frames

class WebGLContractTests(unittest.TestCase):
    def test_reject_invalid_dimensions_and_environment(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)
            for args in (dict(width=361),dict(environment="unknown"),dict(mouth=[0]),dict(seconds=7)):
                with self.assertRaises(ValueError):render_frames(p,p/"out",**args)
            self.assertFalse((p/"out").exists())
