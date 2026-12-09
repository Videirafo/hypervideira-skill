import unittest
from scripts.dialogue_mfa_v70 import normalize_phone,phone_class
class V70(unittest.TestCase):
 def test_position_and_nasal(self):
  for p,v in [("ɔ_B","O"),("o\u0303_I","O"),("u\u0303_I","U"),("ɐ_E","A"),("ɟ_I","E"),("m_I","M"),("v_B","F"),("x_E","E"),("sil","closed")]:self.assertEqual(phone_class(p),v,p)
 def test_unknown(self):
  with self.assertRaises(ValueError):phone_class("unknown_B")
