#!/usr/bin/env python3
"""Test of extract_sched.py (v105, docs/build-v105-extractor-audit-2026-12-01.md): TF's inari order of server match
b2425190 game 3 (TF = team B, core (40, 11)), re-extracted and folded by make_data.seat_of, must equal
bots/v15/race_sched_v100t.py's inari (40, 11) seat (spawns, deaths and every builder's ops, in order). That seat was
made from the old extractor plus the hand patches of ev100t.py (6 destroys added from remove events); the new extractor
must find them all by itself. Skips when the server replay is not on disk (REPLAYS, or the env FLORENT_REPLAYS).
  python3 -I test_extract_sched.py"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
import extract_sched  # noqa: E402
import make_data  # noqa: E402
from race_sched_v100t import SCHEDS_V100T  # noqa: E402

REPLAYS = os.environ.get("FLORENT_REPLAYS", "/tmp/claude-0/-home-user-florent-code-league/"
                         "f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays")
G3 = os.path.join(REPLAYS, "b2425190-8b6b-412f-989d-a34c20b4abf0_game_3.replay26")


@unittest.skipUnless(os.path.exists(G3), "server replay b2425190 game 3 not on disk")
class InariTF(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ex = extract_sched.extract(G3, "B")
        cls.seat = make_data.seat_of(cls.ex)
        cls.ref = SCHEDS_V100T["inari"][(40, 11)]

    def test_all_attributed(self):
        self.assertEqual(self.ex["other"], {})
        self.assertEqual(self.ex["core"], [40, 11])
        self.assertEqual(self.ex["final"], {"collected": 75310, "titanium": 73253, "harvesters": 50})

    def test_eleven_late_conveyor_removals(self):
        # TF's builder 4 removes 11 conveyors r983-992 walking back along its line (the old extractor kept 5)
        late = [a for a in self.ex["sched"][4] if a[1] == "d" and 983 <= a[0] <= 992]
        self.assertEqual(len(late), 11)

    def test_same_as_v100t(self):
        self.assertEqual(self.seat["spawns"], [tuple(x) for x in self.ref["spawns"]])
        self.assertEqual(self.seat["deaths"], list(self.ref["deaths"]))
        self.assertEqual(sorted(self.seat["ops"]), sorted(self.ref["ops"]))
        for k in self.ref["ops"]:
            self.assertEqual(canon(self.seat["ops"][k]), canon(self.ref["ops"][k]), k)


G4 = os.path.join(REPLAYS, "b2425190-8b6b-412f-989d-a34c20b4abf0_game_4.replay26")


@unittest.skipUnless(os.path.exists(G4), "server replay b2425190 game 4 not on disk")
class VarangerTF(unittest.TestCase):
    """the same on varanger (game 4, TF = B, core (32, 32)): v100t's seat needed ev100t.py fix_order (builder 4 steps
    before its removals at r986-988); the replay's own order gives it"""

    def test_same_as_v100t(self):
        ex = extract_sched.extract(G4, "B")
        self.assertEqual(ex["other"], {})
        seat = make_data.seat_of(ex)
        ref = SCHEDS_V100T["varanger"][(32, 32)]
        self.assertEqual(seat["spawns"], [tuple(x) for x in ref["spawns"]])
        self.assertEqual(seat["deaths"], list(ref["deaths"]))
        self.assertEqual(sorted(seat["ops"]), sorted(ref["ops"]))
        for k in ref["ops"]:
            self.assertEqual(canon(seat["ops"][k]), canon(ref["ops"][k]), k)


def canon(ops):
    """ops with each run of destroys between two steps / builds sorted: a destroy costs no cooldown (fcode destroy()),
    so destroys made from the same tile with nothing between them commute (the replay has TF's (34,5) before (35,4) at
    r989, v100t's hand insertion the other way)"""
    out, run = [], []
    for a in ops:
        a = tuple(a)
        if a[0] == "d":
            run.append(a)
            continue
        out += sorted(run) + [a]
        run = []
    return out + sorted(run)


if __name__ == "__main__":
    unittest.main()
