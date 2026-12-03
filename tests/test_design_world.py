import unittest
import xml.etree.ElementTree as ET
from importlib.util import find_spec
from scripts.design_world import ENV,SKINS,CAST,OBJECTS,DEFAULT,suggest,plan_script,validate_worlds,build_world
from scripts.design_av import compile_av,overlay_frame


class WorldTests(unittest.TestCase):
    def test_direction(self):
        for text,env in (("praia e litoral","beach"),("cachoeira e cascata","waterfall"),
                         ("estúdio TikTok e câmera","creator-studio"),("boate e DJ","nightclub"),
                         ("montanhas da serra","mountains")):
            self.assertEqual(suggest(text)["world"]["environment"],env)
        self.assertTrue(suggest("praia cachoeira")["review"])
        self.assertTrue(suggest("algo aconteceu")["review"])
        self.assertEqual(suggest("então continua",suggest("praia")["world"])["world"]["environment"],"beach")

    def test_script_and_contract(self):
        project=plan_script(["A praia e o mar","O professor na escola com livro e leitura"])
        p,cues=compile_av(project)
        self.assertEqual(p["durationFrames"],96)
        self.assertEqual(project["worlds"][1]["character"],"teacher")
        self.assertEqual(project["worlds"][1]["object"],"book")
        with self.assertRaises(ValueError):
            validate_worlds([dict(start=0,end=30,**DEFAULT),dict(start=20,end=40,**DEFAULT)],96)
        with self.assertRaises(ValueError):
            compile_av({**project,"worlds":[dict(start=0,end=96,**{**DEFAULT,"environment":"unknown"})]})
        with self.assertRaises(ValueError):
            plan_script(["cena"]*9)

    def test_all_vector_presets(self):
        for i,env in enumerate(ENV):
            spec={**DEFAULT,"environment":env,"skin":list(SKINS)[i%len(SKINS)],
                  "character":list(CAST)[i%len(CAST)],"object":list(OBJECTS)[i%len(OBJECTS)],"motion":"wave"}
            a=build_world(spec,360,640,.5)
            self.assertEqual(a.svg(),build_world(spec,360,640,.5).svg())
            self.assertGreater(len(list(ET.fromstring(a.svg()))),2)
            self.assertIn('data-layer="forearm"',a.svg())

    @unittest.skipUnless(find_spec("PIL"),"Pillow optional")
    def test_raster_animation_and_scene_changes(self):
        project=plan_script(["influencer no TikTok com câmera","cachoeira e cascata"])
        p,cues=compile_av(project)
        worlds=project["worlds"]
        frames=[overlay_frame(p,i,[],worlds) for i in (0,12,48)]
        self.assertEqual(frames[0].size,(360,640))
        self.assertNotEqual(frames[0].tobytes(),frames[1].tobytes())
        self.assertNotEqual(frames[0].tobytes(),frames[2].tobytes())
