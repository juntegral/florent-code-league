"""Unit tests for graphfeat.py on tiny synthetic states. Run: python3 -I tools/replay/test_graphfeat.py"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import graphfeat as G  # noqa: E402

_id = [100]


def E(kind, x, y, team="A", d=None):
    _id[0] += 1
    return {"id": _id[0], "team": team, "kind": kind, "x": x, "y": y, "dir": d}


def S(rows, ents, r=0):
    return G.state_from_dict({"rows": rows, "entities": ents, "r": r})


# 10 x 6 board; A core at (6,1) covers (6..7, 1..2); B core far away at (0,4).
ROWS = ["0000000000",
        "0200000000",
        "0000000000",
        "0000000000",
        "0000000000",
        "0000000000"]


def base():
    return [E("core", 6, 1, "A"), E("core", 0, 4, "B")]


def line_chain():
    """harvester (1,1) -> conveyors (2..5,1) east -> core (6,1)."""
    return base() + [E("harvester", 1, 1)] + [E("conveyor", x, 1, d="east") for x in range(2, 6)]


class Flow(unittest.TestCase):
    def test_line_chain(self):
        f, conn = G.flow_features(S(ROWS, line_chain()), "A")
        self.assertEqual(f["connected"], 1)
        self.assertEqual(f["n_chains"], 1)
        self.assertEqual(f["tiles_per_chain"], [4])
        self.assertEqual(f["chains"][0]["entries"], [[5, 1]])
        self.assertEqual([(c["x"], c["weight"]) for c in f["cuts"]], [(2, 1), (3, 1), (4, 1), (5, 1)])

    def test_conveyor_facing_harvester_takes_nothing(self):   # R-CNV-03
        ents = base() + [E("harvester", 1, 1), E("conveyor", 2, 1, d="west")] + \
            [E("conveyor", x, 1, d="east") for x in range(3, 6)]
        f, _ = G.flow_features(S(ROWS, ents), "A")
        self.assertEqual(f["connected"], 0)
        self.assertEqual(f["cuts"], [])

    def test_conveyor_does_not_push_back_into_facing_conveyor(self):
        ents = base() + [E("harvester", 1, 1), E("conveyor", 2, 1, d="east"), E("conveyor", 3, 1, d="west"),
                         E("conveyor", 4, 1, d="east"), E("conveyor", 5, 1, d="east")]
        f, _ = G.flow_features(S(ROWS, ents), "A")
        self.assertEqual(f["connected"], 0)

    def test_harvester_next_to_core(self):   # R-HAR-01
        rows = [r[:] for r in ROWS]
        rows[1] = "0000020000"   # ore at (5,1), orthogonal to core tile (6,1)
        rows[0] = "0000020000"   # ore at (5,0), diagonal to the core tile (6,1)
        f, _ = G.flow_features(S(rows, base() + [E("harvester", 5, 1), E("harvester", 5, 0)]), "A")
        self.assertEqual(f["connected"], 1)
        self.assertEqual(f["tiles_per_chain"], [0])
        self.assertEqual(f["unconnected_tiles"], [[5, 0]])

    def test_splitter_back_only_and_three_outputs(self):
        # harvester (1,1) -> conv (2,1) E -> splitter (3,1) facing E; outputs E (4,1), N (3,0), S (3,2)
        # only the south branch reaches the core: (3,2) E -> (4,2) E -> (5,2) E -> core (6,2)
        ents = base() + [E("harvester", 1, 1), E("conveyor", 2, 1, d="east"), E("splitter", 3, 1, d="east"),
                         E("conveyor", 3, 2, d="east"), E("conveyor", 4, 2, d="east"), E("conveyor", 5, 2, d="east")]
        f, _ = G.flow_features(S(ROWS, ents), "A")
        self.assertEqual(f["connected"], 1)
        self.assertEqual(f["tiles_per_chain"], [5])
        self.assertEqual(f["belts_with_leak"], 1)     # the splitter has two dead outputs (counted once per belt)
        # fed from the side, the splitter takes nothing
        ents2 = base() + [E("harvester", 1, 1), E("conveyor", 2, 1, d="east"), E("splitter", 3, 1, d="south"),
                          E("conveyor", 3, 2, d="east"), E("conveyor", 4, 2, d="east"), E("conveyor", 5, 2, d="east")]
        f2, _ = G.flow_features(S(ROWS, ents2), "A")
        self.assertEqual(f2["connected"], 0)

    def test_shared_trunk_weight_and_redundancy(self):
        rows = ["0000000000",
                "0200000000",
                "0000000000",
                "0200000000",
                "0000000000",
                "0000000000"]
        # two harvesters (1,1) and (1,3): (2,1) S and (2,3) N both feed (2,2) E -> (3..5,2) E -> core (6,2)
        ents = base() + [E("harvester", 1, 1), E("harvester", 1, 3), E("conveyor", 2, 1, d="south"),
                         E("conveyor", 2, 3, d="north"), E("conveyor", 2, 2, d="east")] + \
            [E("conveyor", x, 2, d="east") for x in range(3, 6)]
        f, _ = G.flow_features(S(rows, ents), "A")
        self.assertEqual(f["connected"], 2)
        w = {(c["x"], c["y"]): c["weight"] for c in f["cuts"]}
        self.assertEqual(w[(2, 2)], 2)
        self.assertEqual(w[(2, 1)], 1)
        self.assertEqual(w[(5, 2)], 2)
        # a second receiver (1,2) E -> (2,2) shared by both harvesters: (2,1) and (2,3) are no longer cuts
        ents.append(E("conveyor", 1, 2, d="east"))
        f2, _ = G.flow_features(S(rows, ents), "A")
        w2 = {(c["x"], c["y"]): c["weight"] for c in f2["cuts"]}
        self.assertNotIn((2, 1), w2)
        self.assertNotIn((2, 3), w2)
        self.assertEqual(w2[(2, 2)], 2)

    def test_enemy_conveyor_is_a_leak(self):   # R-HAR-04
        ents = line_chain() + [E("conveyor", 1, 2, "B", d="south")]
        f, _ = G.flow_features(S(ROWS, ents), "A")
        self.assertEqual(f["connected"], 1)
        self.assertEqual(f["harvesters_with_leak"], 1)
        fb, _ = G.flow_features(S(ROWS, ents), "B")
        self.assertEqual(fb["connected"], 0)

    def test_diagonal_conveyor_is_dead_end(self):
        ents = base() + [E("harvester", 1, 1), E("conveyor", 2, 1, d="northeast")]
        f, _ = G.flow_features(S(ROWS, ents), "A")
        self.assertEqual(f["connected"], 0)
        self.assertEqual(f["diag_belts"], 1)


class Threat(unittest.TestCase):
    def test_spike_reach(self):   # R-SPK-01/03
        st = S(ROWS, line_chain() + [E("spike", 3, 2, "B")])
        feat = G.features(st, "A")
        t = feat["threat"]
        self.assertEqual(t["cuts_covered_by"]["spike"]["count"], 3)   # (2,1) (3,1) (4,1)
        self.assertEqual(t["cuts_covered_weight"], 3)
        self.assertEqual(t["top3_cut_under_spike"], 3)
        self.assertEqual(t["harvesters_covered"], 0)

    def test_gunner_stops_at_first_building_and_wall(self):   # R-GUN-01, doc:1082
        rows = [r[:] for r in ROWS]
        cov = G.threat_cover(S(rows, line_chain() + [E("gunner", 1, 4, "B", d="north")]), "B")
        self.assertIn((1, 3), cov)
        self.assertIn((1, 2), cov)
        self.assertIn((1, 1), cov)          # the harvester: first building, included
        self.assertNotIn((1, 0), cov)
        rows[3] = "0100000000"              # wall at (1,3)
        cov2 = G.threat_cover(S(rows, [E("gunner", 1, 4, "B", d="north")]), "B")
        self.assertEqual(set(cov2), set())

    def test_sentinel_line_pierces(self):   # R-TUR-02, R-SEN-01
        rows = ["0000000000"] * 6
        rows = rows[:3] + ["0010000000"] + rows[4:]   # wall (2,3) on the diagonal line: not a block
        cov = G.threat_cover(S(rows, [E("sentinel", 0, 0, "B", d="east"), E("conveyor", 2, 0, "A", d="east"),
                                      E("sentinel", 0, 5, "B", d="northeast")]), "B")
        self.assertEqual(sorted(p for p in cov if p[1] == 0), [(x, 0) for x in range(1, 6)])
        self.assertEqual(sorted(p for p in cov if p[1] != 0), [(1, 4), (2, 3), (3, 2), (4, 1)])

    def test_spawn_ring(self):   # R-CORE-02
        # core A covers (6..7, 1..2); its ring is x 5..8, y 0..3. A spike at (4,3) (Chebyshev 2, legal by R-SPK-02)
        # reaches (3..5, 2..4): ring tiles (5,2) and (5,3).
        st = S(ROWS, base() + [E("spike", 4, 3, "B")])
        t = G.features(st, "A")["threat"]
        self.assertEqual(t["spawn_ring"], 12)
        self.assertEqual(t["spawn_ring_covered_spike"], 2)
        rows = [r[:] for r in ROWS]
        rows[0] = "0000011110"   # walls on the ring's top row
        self.assertEqual(G.features(S(rows, base()), "A")["threat"]["spawn_ring"], 8)


class FrontierDistance(unittest.TestCase):
    def test_frontier_split_and_wall(self):
        rows = ["0000000", "0000000"]
        st = S(rows, [E("builder_bot", 0, 0, "A"), E("builder_bot", 6, 0, "B")])
        fr = G.frontier_features(st, "A")
        self.assertEqual(fr["territory"], {"us": 6, "them": 6, "tie": 2})
        self.assertEqual(fr["share"], 0.5)
        self.assertEqual(fr["frontier_tiles"], 2)
        rows2 = ["0010000", "0010000"]      # wall column at x=2 seals A in 4 tiles
        fr2 = G.frontier_features(S(rows2, [E("builder_bot", 0, 0, "A"), E("builder_bot", 6, 0, "B")]), "A")
        self.assertEqual(fr2["territory"], {"us": 4, "them": 8, "tie": 0})
        self.assertEqual(fr2["frontier_tiles"], 0)

    def test_ore_in_territory(self):
        rows = ["2000004", "0000000"]
        fr = G.frontier_features(S(rows, [E("builder_bot", 0, 1, "A"), E("builder_bot", 6, 1, "B")]), "A")
        self.assertEqual(fr["ore_ti"], {"us": 1, "them": 0})
        self.assertEqual(fr["ore_v"], {"us": 0, "them": 1})

    def test_distance_around_harvester_and_wall(self):
        rows = [r[:] for r in ROWS]
        rows[3] = "1111101111"    # gap at x=5
        st = S(rows, line_chain() + [E("builder_bot", 2, 5, "B")])
        d = G.features(st, "A")["distance"]
        # (2,5) -> (3,5)(4,5)(5,5)(5,4)(5,3)(5,2) = 6 steps to stand next to cut (5,1); 7 to stand on it
        self.assertEqual(d["min_attack_steps"], 6)
        self.assertEqual(d["min_steps"], 7)

    def test_no_cuts(self):
        d = G.features(S(ROWS, base() + [E("builder_bot", 2, 5, "B")]), "A")["distance"]
        self.assertIsNone(d["min_steps"])


class Series(unittest.TestCase):
    def test_firsts(self):
        st0 = S(ROWS, line_chain() + [E("builder_bot", 9, 5, "B")], r=0)
        two = line_chain() + [E("harvester", 1, 0)]
        rows = [r[:] for r in ROWS]
        rows[0] = "0200000000"
        rows_two = rows
        st1 = S(rows_two, two + [E("conveyor", 2, 0, d="south")] + [E("builder_bot", 9, 5, "B")], r=1)
        # round 2: trunk conveyor (3,1) gone -> both disconnected; spike next to (2,1)
        ch = [e for e in two if not (e["kind"] == "conveyor" and e["x"] == 3)]
        st2 = S(rows_two, ch + [E("conveyor", 2, 0, d="south"), E("spike", 2, 2, "B"), E("builder_bot", 9, 5, "B")], r=2)
        st3 = S(rows_two, two + [E("conveyor", 2, 0, d="south"), E("spike", 3, 2, "B"), E("builder_bot", 9, 5, "B")]
                + [E("builder_bot", x, 5, "B") for x in range(0, 9)], r=3)
        out = G.series([st0, st1, st2, st3], "A", every=2)
        self.assertEqual(out["firsts"]["connected_drop2"]["round"], 2)
        self.assertEqual(out["firsts"]["spike_on_top3_cut"]["round"], 3)
        self.assertEqual([r["r"] for r in out["rows"]], [0, 2, 3])
        self.assertEqual(out["rows"][1]["conn"], 0)


class Guard(unittest.TestCase):
    def test_holdout_match_and_top5_refused(self):
        import json
        root = G.ROOT
        hold = None
        with open(os.path.join(root, "ops", "challenges.jsonl")) as fh:
            for line in fh:
                r = json.loads(line)
                if r.get("set") == "top5_holdout" and r.get("match_id"):
                    hold = r["match_id"]
                    break
        if hold:
            with self.assertRaises(SystemExit):
                G.refuse_holdout("/nonexistent/%s_game_1.replay26" % hold)
        top = sorted(G._top5())
        if top:
            for m in ("lofoten", "samso", "inari"):
                with self.assertRaises(SystemExit):
                    G.refuse_holdout("/nonexistent/x.replay26", map_name=m, opponent_id=top[0])
        with self.assertRaises(SystemExit):   # server match whose map cannot be told
            G.refuse_holdout("/nonexistent/00000000-0000-0000-0000-000000000000_game_1.replay26")

    def test_sealed_name_refused(self):
        for m in ("sognefjord", "aland", "andoya", "gotland", "varanger"):
            with self.assertRaises(SystemExit):
                G.refuse_holdout("/nonexistent/%s_x.replay26" % m)
            with self.assertRaises(SystemExit):
                G.refuse_holdout("/nonexistent/x.replay26", map_name=m)


if __name__ == "__main__":
    unittest.main(verbosity=1)
