import unittest
from scripts.route import route
from scripts.catalog import build
from scripts.validate import MODULES
class PremiumLowTicket(unittest.TestCase):
    def test_routes(self):
        for task in ("criar um ebook", "low ticket", "produto digital", "workbook educativo", "digital product"):
            self.assertIn("premium-low-ticket", route(task))
        self.assertNotIn("premium-low-ticket", route("corrigir PostgreSQL"))
    def test_module_registered(self):
        self.assertIn("premium-low-ticket", MODULES)
        self.assertTrue(any(item["id"] == "premium-low-ticket" for item in build()))
