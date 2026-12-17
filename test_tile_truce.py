from collections import Counter
from itertools import product
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from tile_truce import choose


ROOT = Path(__file__).resolve().parent
EXAMPLES = ROOT / "examples"


class TileTruceCLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def plan(self, stock, *options):
        path = self.root / "plan.json"
        path.write_text(json.dumps({"tiles": stock, "boards": [
            {"id": f"board-{n}", "options": opts} for n, opts in enumerate(options, 1)
        ]}), encoding="utf-8")
        return path

    def cli(self, code, path):
        result = subprocess.run([sys.executable, "-X", "utf8", ROOT / "tile_truce.py", path],
                                cwd=self.root, capture_output=True, encoding="utf-8", timeout=10)
        self.assertEqual(result.returncode, code, result)
        if code == 2:
            self.assertEqual(result.stdout, "")
            self.assertIn("tile-truce:", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
        else:
            self.assertEqual(result.stderr, "")
        return result.stdout

    def test_demonstration_chooses_a_globally_feasible_set(self):
        path = EXAMPLES / "book-fair.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertTrue(all(Counter(b["options"][0].replace(" ", "")) <= Counter(data["tiles"])
                            for b in data["boards"]))
        first = "".join(b["options"][0].replace(" ", "") for b in data["boards"])
        self.assertEqual(Counter(first) - Counter(data["tiles"]), Counter("E"))
        out = self.cli(0, path)
        self.assertIn("READY | 2 of 3 boards get first choice", out)
        self.assertIn("entrance: BOOKS  (choice 2)", out)
        self.assertIn("seed-table: SEED SWAP  (choice 1)", out)
        self.assertIn("reading-table: READ HERE  (choice 1)", out)
        self.assertIn("O×2", out)
        self.assertNotIn("entrance: BOOK SALE", out)

    def test_shortage_never_called_buildable(self):
        out = self.cli(1, EXAMPLES / "short-one-e.json")
        self.assertTrue(out.startswith("SHORT | need 1 additional tile\nMinimum additions: E×1\n"))
        self.assertIn("not buildable", out)

    def test_optimizes_count_of_first_choices_before_total_rank(self):
        # "BB" is legal but sacrifices the other two first choices. Prefer a
        # fourth-rank "D" that lets both other boards take "B".
        path = self.plan({"A": 0, "B": 2, "C": 0, "D": 1, "X": 1, "Y": 1},
                         ["A", "BB", "C", "D"], ["B", "X"], ["B", "Y"])
        out = self.cli(0, path)
        self.assertIn("board-1: D  (choice 4)", out)
        self.assertIn("READY | 2 of 3", out)

    def test_lower_rank_then_board_order_breaks_ties(self):
        out = self.cli(0, self.plan({"A": 1, "B": 1}, ["A", "B"], ["A", "B"]))
        self.assertIn("board-1: A  (choice 1)", out)
        self.assertIn("board-2: B  (choice 2)", out)
        out = self.cli(0, self.plan({"A": 1, "B": 1}, ["A", "B"], ["A", "Z", "B"]))
        self.assertIn("board-1: B  (choice 2)", out)
        self.assertIn("board-2: A  (choice 1)", out)

    def test_stock_shortage_minimized_before_preferences(self):
        out = self.cli(1, self.plan({}, ["AAAA", "BB"], ["AA", "C"]))
        self.assertIn("need 3 additional tiles", out)
        self.assertIn("Minimum additions: B×2  C×1", out)
        self.assertIn("board-1: BB  (choice 2)", out)

    def test_spaces_and_case_normalize_but_punctuation_consumes_tiles(self):
        path = self.plan({"A": 1, "O": 1, "&": 1}, [" a  & o "])
        out = self.cli(0, path)
        self.assertIn("board-1: A & O", out)
        self.assertIn("pick: &×1  A×1  O×1", out)
        self.assertIn("Minimum additions: &×1", self.cli(
            1, self.plan({"A": 1, "O": 1}, [" a  & o "])))

    def test_invalid_and_over_bound_inputs_exit_two(self):
        for stock, boards in (({"A": True}, [["A"]]), ({"A": -1}, [["A"]]),
                              ({"a": 1}, [["A"]]), ({}, [["  "]]),
                              ({}, [["ß"]]), ({}, [["A", " a "]]),
                              ({}, []), ({}, [["A"]] * 7),
                              ({}, [["A","B","C","D","E"]])):
            with self.subTest(stock=stock, boards=boards):
                self.cli(2, self.plan(stock, *boards))
        path = self.root / "bad.json"
        for raw in ('{"tiles":{"A":1,"A":2},"boards":[]}', 'null',
                    '{"tiles":{},"boards":[{"id":"a","options":["A"]},{"id":"a","options":["B"]}]}'):
            path.write_text(raw, encoding="utf-8")
            self.cli(2, path)
        self.cli(2, self.root / "missing.json")


class IndependentOracle(unittest.TestCase):
    def test_seeded_exhaustive_small_kits_match_string_count_oracle(self):
        rng = random.Random(624115)
        phrases = ["A", "B", "C", "AA", "BB", "CC", "AB", "AC", "ABC", "BBB"]
        for _ in range(200):
            stock = {ch: rng.randrange(5) for ch in "ABC"}
            raw = [rng.sample(phrases, rng.randrange(1, 4)) for _ in range(rng.randrange(1, 5))]
            boards = [(str(n), [(phrase, Counter(phrase)) for phrase in options])
                      for n, options in enumerate(raw)]
            oracle = []
            for ranks in product(*(range(len(options)) for options in raw)):
                combined = "".join(options[rank] for options, rank in zip(raw, ranks))
                shortage = sum(max(0, combined.count(ch) - count) for ch, count in stock.items())
                oracle.append((shortage, -ranks.count(0), sum(ranks), ranks))
            expected_shortage, _, _, expected_ranks = min(oracle)
            score, _, _, needed = choose(Counter(stock), boards)
            self.assertEqual(expected_shortage, sum(needed.values()))
            self.assertEqual(expected_ranks, score[-1])
