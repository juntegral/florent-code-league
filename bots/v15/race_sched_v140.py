"""v140 sognefjord seat A order (docs/build-v140-landing-zone-2026-12-02.md): the v122 order (race_sched_v122: v82 with
one mine on TF's r8 landing tile (8,12)) with a second mine on (8,11), the other landing tile of TF's r7 launcher (13,12)
whose first spike ((7,11)) reaches both my core-side harvesters (6,11) / (6,12) (threat140.py: harm 8, the highest of
the r8 landings; (8,12) 6, (8,13) 3). Builder 0 lays (8,11) from (7,11) at r5 and (8,12) from (7,12) at r7 (TF's r7
launcher throws in round 8 after my builder 0 - turn order = spawn order), then the v122 steps one round later (the
harvesters (6,11) r13 / (6,12) r16; v122 r12 / r15). Played only on a seat whose MAPCFG set has race.alt "v140".
Marks: the order's src "v140 ..." in "race ..." and "race-alt v140 sognefjord core r0"."""
from race_sched_v82 import SCHEDS_V82


def _shift(ops, d):
    return [(o[0], o[1] + d) + tuple(o[2:]) for o in ops]


def _seat_a(s):
    s = dict(s, ops=dict(s["ops"]), alt="v140", src="v140 mines (8,11) r5 (8,12) r7 on " + s["src"])
    o0 = s["ops"][0]
    assert o0[2] == ("m", 4, 5, 11) and o0[6] == ("b", 8, "conveyor", 5, 11, "west") and o0[11] == ("b", 13, "harvester", 6, 12, None)
    s["ops"][0] = [("m", 2, 5, 11), ("m", 3, 6, 11), ("m", 4, 7, 11), ("b", 5, "mine", 8, 11, None), ("m", 6, 7, 12),
                   ("b", 7, "mine", 8, 12, None), ("m", 8, 6, 12), ("m", 9, 5, 12), ("b", 10, "conveyor", 4, 12, "west"),
                   ("b", 11, "conveyor", 5, 11, "west"), ("m", 12, 5, 11), ("b", 13, "harvester", 6, 11, None),
                   ("b", 14, "conveyor", 5, 12, "west"), ("m", 15, 5, 12), ("b", 16, "harvester", 6, 12, None)] + \
        _shift(o0[12:], 3)
    o1 = s["ops"][1]
    assert o1[2] == ("m", 5, 3, 10) and o1[3] == ("m", 6, 3, 9)
    s["ops"][1] = o1[:3] + [("b", 6, "barrier", 4, 10, None)] + _shift(o1[3:], 3)   # +3: builder 0's lag
    return s


SCHEDS_V140 = {"sognefjord": {(2, 11): _seat_a(SCHEDS_V82["sognefjord"][(2, 11)])}}


def _seat_a_runner(s):
    """v140e: the v140 order plus one extra builder spawned at r0 on (4,12) (spawn index 0; the two order builders become
    1 and 2) that lays the mines (8,13) r5 from (7,13) and (9,12) r8 from (9,13) - the two r8 landings of TF's r7
    launcher that still beat the two-mine order with a mine-sensing puppet (doc 4.2) - stands on (9,13) at r8 and
    self-destructs at r9 (its +20 % cost scale goes with it)."""
    s = dict(s, ops=dict(s["ops"]), alt="v140e", src="v140e runner (8,13) r5 (9,12) r8 + " + s["src"])
    s["spawns"] = [(0, 4, 12)] + list(s["spawns"])
    run = [("m", 1, 5, 12), ("m", 2, 6, 12), ("m", 3, 6, 13), ("m", 4, 7, 13), ("b", 5, "mine", 8, 13, None),
           ("m", 6, 8, 13), ("m", 7, 9, 13), ("b", 8, "mine", 9, 12, None)]
    s["ops"] = {0: run, 1: s["ops"][0], 2: s["ops"][1]}
    s["deaths"] = [9] + list(s["deaths"])
    return s


SCHEDS_V140E = {"sognefjord": {(2, 11): _seat_a_runner(SCHEDS_V140["sognefjord"][(2, 11)])}}
