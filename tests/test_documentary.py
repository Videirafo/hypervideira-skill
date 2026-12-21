import copy
from pathlib import Path
import tempfile
import unittest
from scripts import documentary as doc

EXAMPLE = Path(__file__).resolve().parents[1] / "examples/creative-project.json"


class DocumentaryTests(unittest.TestCase):
    def setUp(self):
        self.project = doc.schema.load_project(EXAMPLE)
        self.scene = self.project["scenes"][0]

    def test_absolute_frames_and_subtitles(self):
        self.project["duration_frames"] = 120
        second = copy.deepcopy(self.scene)
        second.update(id="vintage-2", start=60, end=120)
        self.project["scenes"].append(second)
        plan, srt = doc.compile_plan(self.project, 1)
        self.assertEqual(plan["inserts"], [[60, 120]])
        self.assertEqual([n for job in plan["jobs"] for n in range(job["start"], job["end"])],
                         list(range(120)))
        self.assertIn("00:00:02,000 --> 00:00:04,000", srt)
        self.assertTrue({59, 60, 119}.issubset(plan["review_frames"]))
        self.assertFalse(plan["render_verified"])

    def test_rounding(self):
        self.assertEqual(doc.stamp(1, 24), "00:00:00,042")
        self.assertEqual(doc.stamp(3600*30, 30), "01:00:00,000")

    def test_invalid(self):
        for value in (0, True, 61):
            with self.assertRaises(ValueError):
                doc.compile_plan(self.project, value)
        for value in ("a\n\nb", "x --> y", "x"*49, "<b>test", "a\rb", "a\u2028b"):
            self.scene["captions"][0]["text"] = value
            with self.assertRaises(ValueError):
                doc.compile_plan(self.project)

    def test_binding_and_paths(self):
        a = doc.compile_plan(self.project)[0]
        self.scene["captions"][0]["text"] = "Mudança"
        self.assertNotEqual(a["project_sha256"], doc.compile_plan(self.project)[0]["project_sha256"])
        self.project["assets"][0]["path"] = "../external"
        with self.assertRaises(ValueError):
            doc.compile_plan(self.project)

    def test_exclusive_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)/"out"
            args = [str(EXAMPLE), str(target)]
            self.assertEqual(doc.main(args), 0)
            self.assertTrue((target/"captions.srt").is_file())
            with self.assertRaises(SystemExit):
                doc.main(args)
