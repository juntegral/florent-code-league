"""Unit tests for judge.py (cell choice, exact t quantiles, TOST, verdict rules, pairing). Run:
python3 -I tools/replay/test_judge.py
The branches themselves are checked end to end by experiments/2026-11-20-judge3 (baseline = server replay)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import judge as J  # noqa: E402

ZERO = {"ti_coll": 50, "conn_end": 3, "wealth_end": 200, "d_core": 0, "d_enemy_core": 0, "h": J.H,
        "ti_share": 0.5, "d_conn": 0, "losses": 0, "lost_value": 0, "placed_value": 0, "value_standing": 100,
        "stock_end": 100, "ents_end": 20, "harv_end": 3, "sq": 0}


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


class TQuantiles(unittest.TestCase):
    def test_against_table(self):
        # two-sided 95 % (0.975) and one-sided 95 % critical values, standard tables (3 decimals)
        for df, q in ((1, 12.706), (2, 4.303), (5, 2.571), (10, 2.228), (21, 2.080), (22, 2.074), (25, 2.060),
                      (29, 2.045), (30, 2.042), (40, 2.021), (60, 2.000), (120, 1.980)):
            self.assertAlmostEqual(J.t975(df), q, places=3)
        for df, q in ((1, 6.314), (10, 1.812), (24, 1.711), (100, 1.660)):
            self.assertAlmostEqual(J.t_ppf(0.95, df), q, places=3)

    def test_cdf_symmetry_and_monotone(self):
        self.assertAlmostEqual(J.t_cdf(0.0, 7), 0.5)
        self.assertAlmostEqual(J.t_cdf(-1.3, 7) + J.t_cdf(1.3, 7), 1.0)
        self.assertLess(J.t_ppf(0.975, 200), J.t_ppf(0.975, 30))
        self.assertAlmostEqual(J.t_ppf(0.025, 9), -J.t_ppf(0.975, 9))


class Tost(unittest.TestCase):
    def test_equivalent_inside_margin(self):
        s = J.summary([0.1, -0.1, 0.05, -0.05, 0.0, 0.1, -0.1, 0.0], margin=0.5)
        self.assertTrue(s["noninf"] and s["nonsup"] and s["equiv"])
        self.assertLess(s["p_noninf"], 0.05)

    def test_noisy_is_not_equivalent(self):
        s = J.summary([3, -3, 2, -2, 4, -4], margin=0.5)
        self.assertFalse(s["noninf"] or s["nonsup"])

    def test_non_inferior_but_not_equivalent(self):
        s = J.summary([5.0, 6.0, 5.5, 6.5, 5.2, 5.8], margin=1.0)       # clearly above +margin
        self.assertTrue(s["noninf"])
        self.assertFalse(s["nonsup"])

    def test_bounds_match_90_interval(self):
        d = [1.0, 2.0, 0.5, 1.5, -0.5, 2.5, 1.0]
        s = J.summary(d, margin=0.2)
        n = len(d)
        mu = sum(d) / n
        sd = (sum((x - mu) ** 2 for x in d) / (n - 1)) ** 0.5
        self.assertAlmostEqual(s["lo90"], round(mu - J.t_ppf(0.95, n - 1) * sd / n ** 0.5, 4), places=4)
        self.assertEqual(s["noninf"], s["lo90"] > -0.2)

    def test_zero_spread(self):
        s = J.summary([0, 0, 0, 0, 0], margin=0.5)
        self.assertTrue(s["equiv"])


class Verdicts(unittest.TestCase):
    def one(self, rs):
        return J.verdicts(rs)[0]

    def test_no_change_is_no_difference(self):
        v = self.one(rows(6, {}))
        self.assertEqual((v["verdict"], v["changed"]), ("no difference", 0))

    def test_better_and_non_inferior_is_a_mistake(self):
        v = self.one(rows(16, {"conn_end": lambda i: 5 + i % 2}))
        self.assertEqual(v["verdict"], "mistake")
        self.assertEqual(v["better"], ["conn_end"])

    def test_better_but_not_non_inferior_is_undetermined(self):
        # conn better beyond noise; ti_coll noisy around -8 (lower 90 % bound below -10): not non-inferior
        v = self.one(rows(16, {"conn_end": lambda i: 5 + i % 2, "ti_coll": lambda i: 50 - 8 + (15 if i % 2 else -15)}))
        self.assertEqual(v["verdict"], "undetermined")
        self.assertIn("non-inferior", v["why"])
        self.assertIn("full-game", v["next_test"])

    def test_worse_and_non_superior_is_good(self):
        v = self.one(rows(16, {"d_core": lambda i: -40 - i % 3}))
        self.assertEqual(v["verdict"], "good")

    def test_enemy_core_lower_is_better(self):
        v = self.one(rows(16, {"d_enemy_core": lambda i: -40 - i % 3}))
        self.assertEqual(v["verdict"], "mistake")

    def test_small_n_never_significant_after_holm(self):
        # 10 pairs all +2 harvesters: exact sign-flip p = 2/1024 per test; Holm over 5 metrics still < 0.05
        v = self.one(rows(10, {"conn_end": 5}))
        self.assertEqual(v["verdict"], "mistake")
        # but with 40 (cell, alt) groups the same data cannot pass Holm over 200 tests
        rs = []
        for c in range(40):
            rs += rows(10, {"conn_end": 5}, cell="C%d" % c)
        vs = J.verdicts(rs)
        self.assertTrue(all(x["verdict"] != "mistake" for x in vs))

    def test_noise_is_undetermined_with_games_needed(self):
        v = self.one(rows(8, {"ti_coll": lambda i: 50 + (20 if i % 2 else -15)}))
        self.assertEqual(v["verdict"], "undetermined")
        self.assertIn("paired games", v["next_test"])

    def test_too_few_games(self):
        v = self.one(rows(3, {"conn_end": 6}))
        self.assertEqual(v["verdict"], "undetermined")
        self.assertIn("more", v["next_test"])


class Pairing(unittest.TestCase):
    def test_short_windows_and_unreproduced_are_dropped(self):
        cells = [{"cell": "C", "games": [("g1", 10), ("g2", 20), ("g3", 30), ("g4", 40)]}]
        base = {("g1", 10): {"reproduced": True, "m": m()}, ("g2", 20): {"reproduced": False, "m": m()},
                ("g3", 30): {"reproduced": True, "m": m(h=J.H - 3)}, ("g4", 40): {"reproduced": True, "m": m()}}
        alts = {("g1", 10, "lean"): {"m": m()}, ("g3", 30, "lean"): {"m": m()}, ("g4", 40, "lean"): {"m": m(h=7)}}
        rows_, drop = J.pair_rows(cells, base, alts, alt_names=("lean",))
        self.assertEqual([r["gid"] for r in rows_], ["g1"])
        self.assertEqual(drop, {"base_not_reproduced": 1, "base_short": 1, "alt_short": 1, "alt_missing": 0})


if __name__ == "__main__":
    unittest.main()
