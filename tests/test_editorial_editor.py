import unittest
from scripts.editorial_editor import editor,settings
from scripts.editorial_review import revision

class EditorTests(unittest.TestCase):
    def fixture(self):
        c={"format":"vertical-video","brief":"</script><b>Demo</b>","width":1080,"height":1920}
        job={"content":c,"job_id":revision(c),"cost_ceiling":0,"dispatch":"not_authorized"}
        return job,{"schema":1,"job_id":job["job_id"],"style":"cinema","motion":"layered","duration":6}
    def test_settings(self):
        j,c=self.fixture()
        self.assertEqual(settings(j,c),c)
    def test_invalid_settings(self):
        j,c=self.fixture()
        for change in ({"duration":31},{"motion":"unknown"},{"style":"unknown"},{"job_id":"stale"},{"extra":True},{"schema":True}):
            with self.assertRaises(ValueError):
                settings(j,{**c,**change})
    def test_html_escapes(self):
        j,c=self.fixture()
        result=editor(j)
        self.assertIn("&lt;/script&gt;&lt;b&gt;Demo&lt;/b&gt;",result)
        self.assertNotIn("</script><b>Demo</b>",result)
        self.assertIn("Exportar configuracao JSON",result)
        self.assertIn("default-src 'none'",result)