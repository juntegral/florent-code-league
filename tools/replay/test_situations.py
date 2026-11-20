"""Unit tests for situations.py. Run: python3 -I tools/replay/test_situations.py
Synthetic data for the geometry, bins, action labels, statistics and verdicts; the held-out guard; and, when the local
replay is present, one real game whose strike rounds are known from experiments/2026-11-20-v8-local (strikemeter)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import situations as S  # noqa: E402

LOCAL = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/v8/b5_senja_B.replay26"


class Geometry(unittest.TestCase):
    def test_cheb_core(self):
        self.assertEqual(S.cheb_core((5, 5), (5, 5)), 0)
        self.assertEqual(S.cheb_core((6, 6), (5, 5)), 0)
        self.assertEqual(S.cheb_core((7, 5), (5, 5)), 1)
        self.assertEqual(S.cheb_core((1, 9), (5, 5)), 4)

    def test_in_half(self):
        self.assertTrue(S.in_half((1, 1), (0, 0), (10, 10)))
        self.assertFalse(S.in_half((9, 9), (0, 0), (10, 10)))
        self.assertFalse(S.in_half((6, 0), (0, 0), (11, 0)))        # equidistant from the centres: nobody's half
        self.assertFalse(S.in_half((1, 1), None, (10, 10)))

    def test_band(self):
        self.assertEqual([S.band(d) for d in (0, 4, 5, 9, 10)], ["near", "near", "mid", "mid", "far"])


def vec(**kw):
    v = {"conn": 0, "ti_rate": 0, "volt": 0, "ammo": 0, "cut_threat": 0, "eb_near": 0, "eb_mid": 0, "eb_far": 0,
         "et_near": 0, "sq": None, "core_hp": 500, "share": 0.5}
    v.update(kw)
    return v


class Keys(unittest.TestCase):
    def test_bins(self):
        self.assertEqual([S.bin_phase(r) for r in (0, 49, 50, 150, 399, 400)], ["open", "open", "r50", "r100", "r200", "r400"])
        self.assertEqual([S.bin_conn(c) for c in (0, 2, 3, 5, 6)], ["0", "1-2", "3-5", "3-5", "6+"])
        self.assertEqual([S.bin_core(h) for h in (500, 499, 250, 249)], ["full", "hurt", "hurt", "low"])
        self.assertEqual([S.bin_share(s) for s in (None, 0.39, 0.4, 0.6, 0.61)], ["-", "lo", "mid", "mid", "hi"])

    def test_key2(self):
        k, k2 = S.keys(60, vec(conn=4, cut_threat=1, eb_mid=2, sq=1, core_hp=300))
        self.assertEqual(k2, "r50|c3-5|thr-cut|en-far|sq1|core-hurt")
        self.assertTrue(k.startswith("r50|c3-5|ti0|vnone|cut1+|ebn0|ebm1+|etn0|sq1|core-hurt|sh-mid"))
        _, k2 = S.keys(10, vec(et_near=1, eb_near=1))
        self.assertEqual(k2, "open|c0|thr-near|en-near|sq-|core-full")


def counts(**kw):
    a = {"built": {}, "built_their_half": {}, "defence_our_half": 0, "turret_their_half": 0, "attack_our_half": 0,
         "attack_their_half": 0, "attack_core": 0, "heals": 0, "turret_fires": 0, "spike_fires": 0, "go": 0, "spawns": 0}
    a.update(kw)
    return a


class Labels(unittest.TestCase):
    def test_priority(self):
        self.assertEqual(S.label_actions(counts()), ("idle", ["idle"]))
        self.assertEqual(S.label_actions(counts(built={"conveyor": 2}))[0], "chain")
        self.assertEqual(S.label_actions(counts(built={"conveyor": 2, "harvester": 1})),
                         ("expand", ["expand", "chain"]))
        self.assertEqual(S.label_actions(counts(go=1, built={"harvester": 1}))[0], "strike")
        self.assertEqual(S.label_actions(counts(heals=3, go=1))[0], "heal")
        self.assertEqual(S.label_actions(counts(attack_our_half=1, heals=1)), ("counter", ["counter", "heal"]))

    def test_actions_from_events(self):
        # A core (0,0), B core (10,10). Our builder attacks a B spike at (2,2) (our half) in round 3 and the B core in
        # round 4; we place a spike at (1,3) (our half) and a harvester; a B gunner fires (not ours).
        life = [{"id": 1, "team": "B", "kind": "spike", "born": 1, "died": None, "x": 2, "y": 2},
                {"id": 2, "team": "B", "kind": "core", "born": -1, "died": None, "x": 10, "y": 10}]
        occ = S.Occupancy(life)
        ev = {3: [[3, "attack", 7, "A", 2, 1, 2, 2]], 4: [[4, "attack", 7, "A", 9, 10, 10, 11]],
              5: [[5, "place", 8, "A", "spike", 1, 3, 40], [5, "place", 9, "A", "harvester", 0, 3, 30],
                  [5, "fire", "B", "gunner", 9, 9, 8, 8]]}
        a = S.actions(ev, 2, 6, "A", {"A": (0, 0), "B": (10, 10)}, occ, None)
        self.assertEqual(a["attack_our_half"], 1)
        self.assertEqual(a["attack_core"], 1)
        self.assertEqual(a["defence_our_half"], 1)
        self.assertEqual(a["built"], {"spike": 1, "harvester": 1})
        self.assertEqual(a["turret_fires"], 0)
        self.assertEqual(S.label_actions(a)[1], ["counter", "strike", "expand"])
        # the window is (r0, r1]: round 2 events are outside
        self.assertEqual(S.actions(ev, 3, 3, "A", {"A": (0, 0), "B": (10, 10)}, occ, None)["attack_our_half"], 0)

    def test_go_in_window(self):
        a = S.actions({}, 2, 5, "A", {"A": (0, 0), "B": (10, 10)}, S.Occupancy([]), [0, 0, 0, 0, 1, 1, 1])
        self.assertEqual(a["go"], 1)
        a = S.actions({}, 4, 6, "A", {"A": (0, 0), "B": (10, 10)}, S.Occupancy([]), [0, 0, 0, 0, 1, 1, 1])
        self.assertEqual(a["go"], 0)


class Stats(unittest.TestCase):
    def test_signflip_exact(self):
        self.assertAlmostEqual(S.signflip_p([1, 1, 1, 1, 1]), 2 / 32.0)
        self.assertAlmostEqual(S.signflip_p([1, -1]), 1.0)
        self.assertEqual(S.signflip_p([]), 1.0)

    def test_signflip_random_is_seeded(self):
        d = [0.1 * (i % 7) - 0.2 for i in range(30)]
        self.assertEqual(S.signflip_p(d), S.signflip_p(d))

    def test_signflip_resolves_small_p(self):
        d = [1.0 + 0.01 * i for i in range(40)]        # all positive: true p = 2 / 2^40
        self.assertLess(S.signflip_p(d), 1e-4)

    def test_perm_p(self):
        self.assertLess(S.perm_p([1.0] * 8, [0.0] * 8), 0.01)
        self.assertEqual(S.perm_p([], [1.0]), 1.0)
        self.assertGreater(S.perm_p([0.1, 0.2, 0.3], [0.2, 0.1, 0.3]), 0.5)

    def test_holm(self):
        self.assertEqual(S.holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])

    def test_pairs_needed(self):
        self.assertIsNone(S.pairs_needed([0.0, 0.0]))
        self.assertGreater(S.pairs_needed([0.1, -0.05, 0.02, 0.0]), 4)
        d = [0.1, -0.05, 0.02, 0.0]
        self.assertGreater(S.pairs_needed(d, m_tests=500), S.pairs_needed(d))

    def test_bh(self):
        q = S.bh([0.01, 0.04, 0.03])
        self.assertEqual([round(x, 4) for x in q], [0.03, 0.04, 0.04])


def pt(gid, key, act, m, g=0):
    return {"gid": gid, "key2": key, "act": act, "down": {"ti_share_next": m, "d_core": g}}


class Verdicts(unittest.TestCase):
    def cell(self, cs, key, act):
        return [c for c in cs if c["key"] == key and c["act"] == act][0]

    def test_good_mistake_undetermined(self):
        ps = []
        for i in range(8):           # in 8 games "expand" is followed by a higher share than "chain"
            ps += [pt("g%d" % i, "K", "expand", 0.6 + 0.01 * i), pt("g%d" % i, "K", "chain", 0.4)]
        for i in range(3):           # "idle" in only 3 games
            ps += [pt("h%d" % i, "K", "idle", 0.5), pt("h%d" % i, "K", "chain", 0.5)]
        cs = S.cells(ps)
        self.assertEqual(self.cell(cs, "K", "expand")["verdict"], "good")
        self.assertEqual(self.cell(cs, "K", "chain")["verdict"], "mistake")
        c = self.cell(cs, "K", "idle")
        self.assertEqual(c["verdict"], "undetermined")
        self.assertIn("too few", c["why"])

    def test_guard_makes_a_mistake(self):
        ps = []
        for i in range(8):           # same share, but our core lost HP after "idle"
            ps += [pt("g%d" % i, "K", "idle", 0.5, -50 - i), pt("g%d" % i, "K", "counter", 0.5, 0)]
        c = self.cell(S.cells(ps), "K", "idle")
        self.assertEqual(c["verdict"], "mistake")
        self.assertIn("core HP", c["why"])

    def test_noise_is_undetermined(self):
        ps = []
        for i in range(8):
            ps += [pt("g%d" % i, "K", "expand", 0.5 + (0.05 if i % 2 else -0.05)), pt("g%d" % i, "K", "chain", 0.5)]
        c = self.cell(S.cells(ps), "K", "expand")
        self.assertEqual(c["verdict"], "undetermined")
        self.assertIn("noise", c["why"])

    def test_unpaired_games_do_not_count(self):
        ps = [pt("a%d" % i, "K", "expand", 0.9) for i in range(10)] + [pt("b%d" % i, "K", "chain", 0.1) for i in range(10)]
        c = self.cell(S.cells(ps), "K", "expand")
        self.assertEqual((c["pairs"], c["verdict"]), (0, "undetermined"))


class Holdout(unittest.TestCase):
    def test_sealed_map_refused_before_reading(self):
        with self.assertRaises(SystemExit):
            S.extract("/nonexistent/x.replay26", "A", map_name="sognefjord")
        with self.assertRaises(SystemExit):
            S.extract("/nonexistent/aland_x.replay26", "A")


@unittest.skipUnless(os.path.isfile(LOCAL), "local replay not present")
class RealGame(unittest.TestCase):
    """v8 (B) vs starter on senja, seed 1; strikemeter gave go 43, place 59, fire 68, first sentinel 60."""

    @classmethod
    def setUpClass(cls):
        cls.o = S.extract(LOCAL, "B", "v3", map_name="senja")

    def test_strike_triggers(self):
        tr = {t: p["r"] for p in self.o["points"] for t in p["triggers"]}
        self.assertEqual((tr.get("go"), tr.get("place"), tr.get("fire")), (43, 59, 68))

    def test_grid_and_downstream(self):
        rs = [p["r"] for p in self.o["points"] if "grid" in p["triggers"]]
        self.assertEqual(rs[:3], [10, 20, 30])
        for p in self.o["points"]:
            self.assertLessEqual(p["down"]["h"], 50)
            self.assertIn(p["act"], S.LABELS)
            self.assertEqual(p["act"], p["acts"][0])
            self.assertTrue(p["won"])

    def test_fire_point_acts_strike(self):
        p = [p for p in self.o["points"] if "place" in p["triggers"]][0]
        self.assertEqual(p["v"]["sq"], 2)
        self.assertIn("strike", p["acts"])


if __name__ == "__main__":
    unittest.main()
