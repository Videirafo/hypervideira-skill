import tempfile
import unittest
from pathlib import Path
from scripts.media_library import build, classify, normalized, identity

class MediaLibraryTests(unittest.TestCase):
    def test_types(self):
        self.assertEqual(classify("test.MP4"), "video")
        self.assertEqual(classify("x.mp3"), "audio")
        self.assertEqual(classify("x.png"), "image")
        self.assertEqual(normalized("Animação"), "animacao")
        self.assertNotEqual(identity("a/x"), identity("b/x"))

    def test_private_inventory_no_execution_and_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)/"source"
            root.mkdir()
            (root/"unsafe & text.txt").write_text("ignored", encoding="utf-8")
            out = Path(tmp)/"derived"
            result = build(root, out)
            self.assertEqual(result["files"], 1)
            self.assertEqual(result["errors"], 0)
            self.assertIn("unsafe &amp; text.txt", (out/"index.html").read_text(encoding="utf-8"))
            with self.assertRaises(ValueError):
                build(root, root/"derived")
            with self.assertRaises(FileExistsError):
                build(root, out)
