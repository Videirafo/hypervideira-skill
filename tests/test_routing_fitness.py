"""Independent routing fixtures: positive, negative and mixed cases."""
import unittest
from scripts.route import route
from scripts.catalog import build, search
from scripts.harness import prepare

CASES = [
  [
    "criar jogos",
    [
      "games"
    ],
    [
      "automation",
      "creative-motion"
    ]
  ],
  [
    "build games",
    [
      "games"
    ],
    [
      "automation"
    ]
  ],
  [
    "corrigir aplicativo",
    [
      "mobile"
    ],
    [
      "games"
    ]
  ],
  [
    "migrar PostgreSQL",
    [
      "engineering"
    ],
    [
      "creative-motion"
    ]
  ],
  [
    "review SQL",
    [
      "engineering"
    ],
    [
      "games"
    ]
  ],
  [
    "avaliar Supabase",
    [
      "engineering"
    ],
    [
      "creative-motion"
    ]
  ],
  [
    "revisar permissões RLS",
    [
      "security"
    ],
    [
      "creative-motion"
    ]
  ],
  [
    "animação de vídeo",
    [
      "creative-motion"
    ],
    [
      "games"
    ]
  ],
  [
    "planejar ERP",
    [
      "saas"
    ],
    [
      "games"
    ]
  ],
  [
    "publicação e rollback",
    [
      "release"
    ],
    [
      "creative-motion"
    ]
  ],
  [
    "auditar inventário",
    [
      "auditor"
    ],
    [
      "games"
    ]
  ],
  [
    "memória e decisão",
    [
      "intelligence"
    ],
    [
      "release"
    ]
  ],
  [
    "jogo mobile",
    [
      "games",
      "mobile"
    ],
    [
      "saas"
    ]
  ],
  [
    "saas crm",
    [
      "saas"
    ],
    [
      "games"
    ]
  ],
  [
    "olá",
    [
      "product"
    ],
    [
      "games",
      "automation"
    ]
  ],
  [
    "endgame",
    [
      "product"
    ],
    [
      "games"
    ]
  ],
  [
    "mobile game saas design security release code",
    [
      "mobile",
      "games",
      "saas",
      "ux-ui",
      "guardian",
      "release",
      "engineering"
    ],
    [
      "creative-motion"
    ]
  ]
]

class RoutingFitnessTests(unittest.TestCase):
    def test_declared_intents(self):
        for task, required, excluded in CASES:
            with self.subTest(task=task):
                selected = set(route(task))
                self.assertTrue({"security", "quality", *required} <= selected)
                self.assertFalse(set(excluded) & selected)

    def test_catalog_shares_new_vocabulary(self):
        entries = build()
        for query, expected in (("jogos", "games"), ("aplicativo", "mobile"),
                                ("postgresql", "engineering")):
            self.assertIn(expected, {entry["id"] for entry in search(entries, query)})

    def test_mixed_context_does_not_silently_omit(self):
        task = CASES[-1][0]
        report = prepare(task, "minimal")
        self.assertEqual(report["decision"], "REVIEW_REQUIRED")
        self.assertTrue(report["omitted_modules"])
        self.assertEqual(prepare(task, "deep")["decision"], "READY_FOR_REVIEW")

    def test_fallback_and_whole_words(self):
        self.assertEqual(route("endgame"), route("ola"))
        self.assertIn("games", route("JOGOS"))


class CreativeProductionRoutingTests(unittest.TestCase):
    def test_production_intents(self):
        for task in ('roteiro de documentário', 'sincronizar locução', 'storyboard', 'render Remotion', 'FFmpeg', 'keyframes', 'terror folclore', 'legendas', 'mapa histórico SVG', 'GeoJSON', 'cartografia animada', 'chibi'):
            with self.subTest(task=task):
                self.assertIn('creative-motion', route(task))
        self.assertNotIn('creative-motion', route('corrigir permissões do banco'))

    def test_design_motion_intents(self):
        for task in ('Figma para vídeo', 'HyperFrames', 'GSAP'):
            self.assertIn('creative-motion', route(task))
        self.assertNotIn('creative-motion', route('abrir Figma'))

    def test_catalog_production_vocabulary(self):
        self.assertIn('creative-motion', {entry['id'] for entry in search(build(), 'storyboard')})
class CompetencyRoutingTests(unittest.TestCase):
    def test_new_intents(self):
        for task, module in (("Blender rigging", "creative-motion"), ("personagem consistente", "creative-motion"), ("telefonia", "automation"), ("cobrança", "saas"), ("campanha", "product")):
            self.assertIn(module, route(task))

class HistoricalShortRoutingTests(unittest.TestCase):
    def test_preset_intents(self):
        for task in ('desenho animado de história', 'desenho-animado-historia', 'nanquim', 'shorts'):
            self.assertIn('creative-motion', route(task))
        self.assertNotIn('creative-motion', route('história do banco de dados'))

