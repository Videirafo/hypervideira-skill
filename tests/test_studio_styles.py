import unittest
from scripts.studio_styles import brief

class StyleTests(unittest.TestCase):
    def test_code_motion(self):
        b=brief("code-motion",14,False)
        self.assertEqual(b["engine"],"html-svg-motion")
        self.assertEqual(b["delivery"]["frames"],420)
        self.assertFalse(b["publication_authorized"])
        self.assertTrue(b["integration_pending"])
    def test_dialogue_no_silent_substitution(self):
        with self.assertRaises(ValueError):brief("dialogue-cartoon",13,False)
        b=brief("dialogue-cartoon",13,True)
        self.assertEqual(b["engine"],"articulated-vector")
        self.assertIn("separate speaker tracks",b["audio"])
    def test_bad_input(self):
        for style,duration,voice in (("unknown",10,True),("code-motion",True,False),("cinematic-3d",61,True)):
            with self.assertRaises(ValueError):brief(style,duration,voice)
