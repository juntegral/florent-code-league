#!/usr/bin/env python3
"""Test arms: copies of a base upload folder whose mapcfg.py gets the arm's andoya / sognefjord overrides appended
(MAPCFG[map] replaced). Scratch only.
  python3 -I mkvar.py OUT BASEFOLDER [ARM ...]      (default: every arm in ARMS)"""
import os
import shutil
import sys

AND_A = ((2, 5), ((9, 5), (10, 5), (10, 2), (10, 6), (9, 4), (10, 4), (8, 4), (10, 9), (9, 3), (10, 8), (9, 6), (9, 7), (8, 7), (10, 12)))
AND_B = ((20, 5), tuple((23 - x, y) for x, y in AND_A[1]))
SOG_A = ((2, 11), ((14, 11), (14, 12), (14, 10), (16, 8), (16, 11), (16, 10), (15, 11), (15, 12), (15, 10), (15, 13), (15, 9), (16, 9),
                    (16, 13), (14, 8)))
SOG_B = ((32, 11), tuple((35 - x, y) for x, y in SOG_A[1]))
LAND_AND = {"land.mines": (1000, AND_A, AND_B), "land.watch": 3}
LAND_SOG = {"land.mines": (1000, SOG_A, SOG_B), "land.watch": 3}
RAID_AND = {"throw.raid": (40, 40, 10, ((2, 5), (10, 10), (9, 10), ((14, 10), (13, 10), (14, 8), (13, 12), (14, 11), (13, 8),
                                                                (14, 9), (15, 10))),
                             ((20, 5), (13, 10), (14, 10), ((9, 10), (10, 10), (9, 8), (10, 12), (9, 11), (10, 8), (9, 9),
                                                            (8, 10))))}
RAID_SOG = {"throw.raid": (40, 40, 10, ((2, 11), (16, 15), (15, 15), ((19, 13), (20, 14), (19, 12), (20, 13), (19, 15), (21, 14),
                                                                  (20, 15), (19, 14))),
                             ((32, 11), (19, 15), (20, 15), ((16, 13), (15, 14), (16, 12), (15, 13), (16, 15), (14, 14),
                                                             (15, 15), (16, 14))))}
RACE = {"race.sched": "andoya", "race.sched_cap": 14, "race.adopt": True}
FERRY = {"raid.ferry": 60}
ARMS = {
    "cur": None,                                                         # the base as it is
    "l1": {"andoya": dict(FERRY, **RACE, **LAND_AND), "sognefjord": dict(FERRY, **LAND_SOG)},
    "l2": {"andoya": dict(FERRY, **LAND_AND), "sognefjord": dict(FERRY, **LAND_SOG)},      # no andoya opening
    "l3": {"andoya": dict(RACE, **LAND_AND), "sognefjord": dict(LAND_SOG)},                # no ferry
    "l4": {"andoya": dict(LAND_AND), "sognefjord": dict(LAND_SOG)},                        # mines only
    "r1": {"andoya": dict(FERRY, **LAND_AND, **RAID_AND), "sognefjord": dict(FERRY, **LAND_SOG, **RAID_SOG)},
    "r2": {"andoya": dict(LAND_AND, **RAID_AND), "sognefjord": dict(LAND_SOG, **RAID_SOG)},             # no ferry
    "fin": {"andoya": dict(FERRY, **LAND_AND, **RAID_AND),
            "sognefjord": dict(FERRY, **LAND_SOG, **RAID_SOG, **{"land.n": 3})},                     # the kept set
    "l5": {"andoya": dict(LAND_AND, **{"land.watch": 0}), "sognefjord": dict(LAND_SOG, **{"land.watch": 0})},
}

out, base = sys.argv[1], sys.argv[2]
for name in sys.argv[3:] or ARMS:
    arm = ARMS[name]
    dst = os.path.join(out, name)
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(base, dst)
    if arm:
        with open(os.path.join(dst, "mapcfg.py"), "a") as f:
            f.write("\n# test arm %s (experiments/2026-11-30-v67-throw/mkvar.py)\n" % name)
            for m, v in arm.items():
                f.write("MAPCFG[%r] = %r\n" % (m, v))
    print(dst, arm)
