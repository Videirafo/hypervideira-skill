import unittest
from scripts.privacy import inspect

class PrivacyTests(unittest.TestCase):
    def test_email(self):
        self.assertIn("email", inspect("person" + "@" + "example.invalid"))
    def test_ip(self):
        self.assertIn("ipv4", inspect(".".join(["192", "0", "2", "10"])))
    def test_unapproved_url(self):
        self.assertIn("unapproved_url", inspect("https:" + "//example.invalid"))
    def test_unapproved_repository(self):
        self.assertIn("unapproved_url", inspect("https:" + "//github.com/example/private-demo"))
    def test_local_path(self):
        self.assertIn("local_path", inspect("/" + "root/" + "demo"))
    def test_public_reference(self):
        self.assertEqual(inspect("https:" + "//github.com/garrytan/gstack"), set())
    def test_design_reference_exact_only(self):
        from scripts.privacy import PUBLIC_REFERENCE_URLS
        for url in PUBLIC_REFERENCE_URLS:
            self.assertEqual(inspect(url), set())
            self.assertIn("unapproved_url", inspect(url + "?private=example"))
            self.assertIn("unapproved_url", inspect(url + "/private"))
    def test_generic_example(self):
        self.assertEqual(inspect("A fictional local project; no credentials required."), set())
