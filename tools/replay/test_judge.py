"""Unit tests for judge.py (cell choice, interval table, verdict rules). Run: python3 -I tools/replay/test_judge.py
The branches themselves are checked end to end by experiments/2026-11-20-judge (baseline = server replay)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import judge as J  # noqa: E402

ZERO = {"d_conn": 0, "ti_share": 0.5, "d_core": 0, "losses": 0, "d_enemy_core": 0, "sq": 0}


def m(**kw):
    d = dict(ZERO)
    d.update(kw)
    return d


def rows(n, alt_kw, cell="C", alt="lean", base_kw=None):
    return [{"cell": cell, "alt": alt, "gid": "g%d" % i, "base": m(**(base_kw or {})),
             "alt_m": m(**{k: (v(i) if callable(v) else v) for k, v in alt_kw.items()})} for i in range(n)]


class Cells(unittest.TestCase):
    def test_select(self):
        pts = [{"gid": "g%d" % i, "version": 5, "key2": "K", "act": "chain", "r": 30 + i} for i in range(6)]
        pts += [{"gid": "g0", "version": 5, "key2": "K", "act": "chain", "r": 10}]           # first round per game wins
        pts += [{"gid": "h%d" % i, "version": 5, "key2": "L", "act": "idle", "r": 5} for i in range(4)]   # < 5 games
        pts += [{"gid": "x%d" % i, "version": 3, "key2": "K", "act": "chain", "r": 5} for i in range(9)]  # not v5
        pts += [{"gid": "y%d" % i, "version": 5, "key2": "G", "act": "expand", "r": 5} for i in range(9)]  # decided
        cells = [{"key": "K", "act": "chain", "verdict": "undetermined"},
                 {"key": "L", "act": "idle", "verdict": "undetermined"},
                 {"key": "G", "act": "expand", "verdict": "good"}]
        games = [{"gid": "s%d" % i, "status": "decoded", "version": 5,
                  "spike_chain_core": [{"round": 70 + i}, {"round": 40 + i}]} for i in range(5)]
        games.append({"gid": "s9", "status": "decoded", "version": 5, "spike_chain_core": [{"round": 90}]})
        sel = J.select_cells(pts, games, cells)
        self.assertEqual([c["cell"] for c in sel], ["K :: chain", J.SPIKE_CELL])
        self.assertEqual(dict(sel[0]["games"])["g0"], 10)
        self.assertEqual(sorted(dict(sel[1]["games"]).values()), [40, 41, 42, 43, 44])


class Stats(unittest.TestCase):
    def test_t_table(self):
        self.assertGreater(J.t975(4), J.t975(10))
        self.assertAlmostEqual(J.t975(100), 1.96)

    def test_summary(self):
        s = J.summary([1.0, 1.0, 1.0])
        self.assertEqual((s["mean"], s["sd"], s["lo"], s["hi"]), (1.0, 0.0, 1.0, 1.0))


class Verdicts(unittest.TestCase):
    def one(self, rs):
        return J.verdicts(rs)[0]

    def test_no_change_is_no_difference(self):
        v = self.one(rows(6, {}))
        self.assertEqual((v["verdict"], v["changed"]), ("no difference", 0))

    def test_alternative_better_makes_a_mistake(self):
        v = self.one(rows(8, {"d_conn": lambda i: 2 + i % 2}))
        self.assertEqual((v["verdict"], v["alt_vs_recorded"]), ("mistake", "better"))

    def test_alternative_worse_makes_good(self):
        v = self.one(rows(8, {"losses": lambda i: 3 + i % 2}))          # more of our losses: worse
        self.assertEqual((v["verdict"], v["alt_vs_recorded"]), ("good", "worse"))

    def test_enemy_core_lower_is_better(self):
        v = self.one(rows(8, {"d_enemy_core": lambda i: -40 - i}))
        self.assertEqual(v["verdict"], "mistake")

    def test_mixed_is_undetermined_with_a_test(self):
        v = self.one(rows(8, {"d_conn": lambda i: 2 + i % 2, "d_core": lambda i: -50 - i}))
        self.assertEqual(v["verdict"], "undetermined")
        self.assertIn("mixed", v["why"])
        self.assertIn("next_test", v)

    def test_noise_is_undetermined_with_games_needed(self):
        v = self.one(rows(6, {"ti_share": lambda i: 0.5 + (0.2 if i % 2 else -0.15)}), )
        self.assertEqual(v["verdict"], "undetermined")
        self.assertIn("paired games", v["next_test"])

    def test_too_few_games(self):
        v = self.one(rows(3, {"d_conn": 3}))
        self.assertEqual(v["verdict"], "undetermined")
        self.assertIn("more", v["next_test"])


if __name__ == "__main__":
    unittest.main()
