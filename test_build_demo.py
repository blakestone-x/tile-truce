from pathlib import Path
import re
import subprocess
import sys
import unittest

from build_demo import panel
from tile_truce import choose, format_tiles, read_plan


ROOT = Path(__file__).resolve().parent


class BrowserDemoSource(unittest.TestCase):
    def test_generator_matches_committed_single_file(self):
        result = subprocess.run([sys.executable, ROOT / "build_demo.py"],
                                capture_output=True, check=True, timeout=10)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout, (ROOT / "demo.html").read_bytes())
        text = result.stdout.decode("utf-8")
        self.assertNotRegex(text, r'<(?:script|link|iframe)\b|\b(?:src|href)="https?://')
        self.assertEqual(text.count(" checked"), 1)
        self.assertIn('value="usual" aria-describedby="heading-usual" checked', text)

    def test_every_demo_scenario_matches_solver_and_stock(self):
        stock, boards = read_plan(ROOT / "examples" / "book-fair.json")
        text = (ROOT / "demo.html").read_text(encoding="utf-8")
        for name, delta in (("more", 1), ("usual", 0), ("less", -1)):
            with self.subTest(name=name):
                trial = stock.copy()
                trial["E"] += delta
                score, selected, _, needed = choose(trial, boards)
                markup = text.split(f'id="result-{name}"', 1)[1].split("</section>", 1)[0]
                self.assertEqual(markup.count('class="tile"'), trial["E"])
                self.assertEqual(markup.count('class="tile missing"'), needed["E"])
                self.assertEqual(re.findall(r'class="phrase">([^<]+)<', markup),
                                 [phrase for phrase, _ in selected])
                if score[0]:
                    self.assertIn(f"Short · {score[0]} additional tile", markup)
                    self.assertIn(f"not buildable without {format_tiles(needed)}", markup)
                else:
                    self.assertIn(f"Ready · {len(boards) - score[1]} of {len(boards)}", markup)

    def test_approved_phrase_ampersand_is_markup_escaped(self):
        from collections import Counter
        html = panel("usual", Counter("A&B"), [("sample", [("A&B", Counter("A&B"))])])
        self.assertIn('class="phrase">A&amp;B', html)
        self.assertIn("&amp;×1", html)
