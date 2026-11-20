"""Unit tests for branch.py's action recovery on synthetic turns. Run: python3 -I tools/replay/test_branch.py
(The whole-game check against server replays is experiments/2026-11-20-branch-feasibility/fidelity.py.)"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import branch as B  # noqa: E402


def ents():
    return {1: {"team": "A", "kind": "core", "x": 0, "y": 0, "dir": None},
            10: {"team": "A", "kind": "builder_bot", "x": 3, "y": 3, "dir": None},
            20: {"team": "B", "kind": "spike", "x": 5, "y": 5, "dir": None},
            30: {"team": "A", "kind": "conveyor", "x": 3, "y": 4, "dir": 3},
            40: {"team": "B", "kind": "builder_bot", "x": 6, "y": 5, "dir": None}}


def seg(r, uid, ups, e=None):
    e = e or ents()
    teams = {"A": {}, "B": {}}
    warn = []
    B._segment(r, uid, ups, e, teams, warn)
    return teams, warn, e


class Segments(unittest.TestCase):
    def test_move_build_heal_fire(self):
        ups = [{"move_builder_bot": {"id": 10, "to": {"x": 4, "y": 3}}},
               {"builder_build": {"id": 10, "target": {"x": 4, "y": 2}}},
               {"place_entity": {"entity": {"id": 50, "position": {"x": 4, "y": 2}, "conveyor": {"direction": 7}}}},
               {"builder_heal": {"id": 10, "target": {"x": 3, "y": 4}}},
               {"builder_attack": {"id": 10, "target": {"x": 5, "y": 3}}}]
        t, w, e = seg(7, 10, ups)
        self.assertEqual(t["A"]["7"]["10"], [["move", 4, 3], ["build", "conveyor", 4, 2, 7], ["heal", 3, 4],
                                             ["fire", 5, 3]])
        self.assertEqual(w, [])
        self.assertEqual((e[10]["x"], e[10]["y"]), (4, 3))

    def test_core_spawn_and_convert(self):
        ups = [{"place_entity": {"entity": {"id": 60, "position": {"x": 2, "y": 1}, "builder_bot": {}}}},
               {"core_convert_ammo": {"amount": 10}}]
        t, _, _ = seg(0, 1, ups)
        self.assertEqual(t["A"]["0"]["1"], [["spawn", 2, 1], ["convert", 10]])

    def test_spike_rows_collapse(self):
        ups = [{"fire_turret": {"from": {"x": 5, "y": 5}, "to": {"x": 6, "y": 5}}},
               {"update_hp": {"id": 40, "delta": -12}},
               {"fire_turret": {"from": {"x": 5, "y": 5}, "to": {"x": 4, "y": 4}}}]
        t, _, _ = seg(9, 20, ups)
        self.assertEqual(t["B"]["9"]["20"], [["spike"]])

    def test_destroy_vs_kill(self):
        # removal without damage in the segment: our builder destroyed our conveyor
        t, _, _ = seg(3, 10, [{"remove_entity": {"id": 30}}])
        self.assertEqual(t["A"]["3"]["10"], [["destroy", 3, 4]])
        # removal after damage is a consequence, not an action
        t, _, _ = seg(3, 20, [{"fire_turret": {"from": {"x": 5, "y": 5}, "to": {"x": 3, "y": 4}}},
                              {"update_hp": {"id": 30, "delta": -20}}, {"remove_entity": {"id": 30}}])
        self.assertEqual(t["B"]["3"]["20"], [["spike"]])

    def test_self_destruct_and_rotate(self):
        t, _, _ = seg(4, 10, [{"remove_entity": {"id": 10}}])
        self.assertEqual(t["A"]["4"]["10"], [["self_destruct"]])
        e = ents()
        e[70] = {"team": "A", "kind": "gunner", "x": 1, "y": 3, "dir": 1}
        t, _, _ = seg(5, 70, [{"place_entity": {"entity": {"id": 70, "position": {"x": 1, "y": 3},
                                                           "gunner": {"direction": 6}}}}], e)
        self.assertEqual(t["A"]["5"]["70"], [["rotate", 6]])


if __name__ == "__main__":
    unittest.main()
