"""v122 sognefjord orders (docs/build-v122-sognefjord-tf-2026-12-01.md): the v82 orders (race_sched_v82, Fable Maximus'
economy builders) with builder 0's idle steps (r4-r7: (5,11) (5,10) (5,9) (5,10) seat A, the mirror seat B) replaced by a
walk that lays one mine on TF's first landing tile and comes back to the order. Played only on a seat whose MAPCFG set
has race.alt "v122" (race_sched.seat_for_cfg).

Why: TF's r0 builder hops launchers r1-r7 (31,11) -> (8,12) seat A / (4,11) -> (27,12) seat B and lands at r8 on that
tile in all 7 server games since v83 (2c582c0b g6, 75e6bb6b g4, 9ccbafcd g7 seat A; 7b487a07 g2, b5faf1f2 g2, b1df6544
g3, c6254c58 g2 seat B); at r9 it builds the spike (7,12) / (28,12) beside my core-side Ti pair, which kills both
harvesters by r18-r26 and my economy never comes back (Ti collected 50-280 by the end). A mine is hidden from the other
team and a builder thrown onto an enemy mine sets it off (40 = a builder's HP; docs/florent-docs.md Mine, Launcher). The
landing tile is beyond the sight of TF's builder and launcher until r7 (launcher r2 26 at (13,12) / (22,12): the tile at
25, my builder at 36 or more), and my builder 0 (spawned r1) acts before TF's r7 launcher in round 8 (turn order =
spawn order), so a mine laid by r8 is in time; this order lays it r6 (both seats).
Cost: one mine (6 Ti, +1 % scale while it stands); seat A's two core-side harvesters come 2 rounds later (r12 / r15),
seat A's barrier (4,10) moves from builder 0 r3 to builder 1 r6 (its later steps +2, builder 0's lag). Seat B keeps
every v82 round from r8 on and builder 1's whole order: builder 0 is spawned at r0 instead of r1, builds its conveyor
(31,11) r1 and barrier (31,13) r2, walks r3-r5, lays the mine r6 and builds the conveyor (30,12) from (29,12) at r8.
(Two earlier seat-B versions lost: builder 0 one round late from r8 lost to SENTRY and the mirror 3 of 3 each -
SENTRY's thrown builder took (30,10) at r14, the tile builder 0 steps on at r14 in the v82 order, and both race
builders stood blocked r15-r70; the barrier moved to builder 1 (builder 1 +1 round) still lost the mirror 3 of 3. The
engine allows one move or one action a round, so race_sched's seat "both" cannot make up a round: docs/florent-docs.md
Build "A successful move or action blocks the other for the rest of that round".)
Marks: the order's src "v122 ..." in "race ..." and "race-alt v122 sognefjord core r0"."""
from race_sched_v82 import SCHEDS_V82


def _shift(ops, d):
    return [(o[0], o[1] + d) + tuple(o[2:]) for o in ops]


def _seat_a(s):
    s = dict(s, ops=dict(s["ops"]), alt="v122", src="v122 mine (8,12) r6 on " + s["src"])
    o0 = s["ops"][0]
    assert o0[2] == ("m", 4, 5, 11) and o0[6] == ("b", 8, "conveyor", 5, 11, "west") and o0[11] == ("b", 13, "harvester", 6, 12, None)
    s["ops"][0] = [("m", 2, 5, 11), ("m", 3, 6, 11), ("m", 4, 7, 11), ("m", 5, 7, 12), ("b", 6, "mine", 8, 12, None),
                   ("m", 7, 6, 12), ("m", 8, 5, 12), ("b", 9, "conveyor", 4, 12, "west"), ("b", 10, "conveyor", 5, 11, "west"),
                   ("m", 11, 5, 11), ("b", 12, "harvester", 6, 11, None), ("b", 13, "conveyor", 5, 12, "west"),
                   ("m", 14, 5, 12), ("b", 15, "harvester", 6, 12, None)] + _shift(o0[12:], 2)
    o1 = s["ops"][1]
    assert o1[2] == ("m", 5, 3, 10) and o1[3] == ("m", 6, 3, 9)
    s["ops"][1] = o1[:3] + [("b", 6, "barrier", 4, 10, None)] + _shift(o1[3:], 2)   # +2: builder 0's lag
    return s


def _seat_b(s):
    s = dict(s, ops=dict(s["ops"]), alt="v122", src="v122 mine (27,12) r6 on " + s["src"])
    o0 = s["ops"][0]
    assert s["spawns"][0] == (1, 31, 12) and o0[0] == ("b", 2, "conveyor", 31, 11, "east") and \
        o0[1] == ("b", 3, "barrier", 31, 13, None) and o0[6] == ("b", 8, "conveyor", 30, 12, "east")
    s["spawns"] = [(0, 31, 12)] + list(s["spawns"][1:])     # builder 0 one round earlier (TF's first builder: r0)
    s["ops"][0] = _shift(o0[:2], -1) + [("m", 3, 30, 12), ("m", 4, 29, 12), ("m", 5, 28, 12), ("b", 6, "mine", 27, 12, None),
                                        ("m", 7, 29, 12)] + o0[6:]  # r8 on: the v82 rounds ((30,12) from (29,12))
    return s


_V82 = SCHEDS_V82["sognefjord"]
SCHEDS_V122 = {"sognefjord": {(2, 11): _seat_a(_V82[(2, 11)]), (32, 11): _seat_b(_V82[(32, 11)])}}
