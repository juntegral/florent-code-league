#!/usr/bin/env python3
"""Job lists of v139 (run139.py form `US OPP MAP SEAT SEED`).
  python3 -I jobs139.py ARMS OPPS MAPS SEEDS [SEATS]   (comma lists; MAPS "all" = the 15 rotation maps; SEEDS a-b or list)"""
import sys

ALL = ("aland andoya dovre fano gotland hallands heimaey inari lofoten oresund samso senja sognefjord tjorn "
       "varanger").split()
arms, opps, maps, seeds = sys.argv[1].split(","), sys.argv[2].split(","), sys.argv[3], sys.argv[4]
seats = sys.argv[5].split(",") if len(sys.argv) > 5 else ["A", "B"]
maps = ALL if maps == "all" else maps.split(",")
if "-" in seeds:
    a, b = seeds.split("-")
    seeds = list(range(int(a), int(b) + 1))
else:
    seeds = [int(v) for v in seeds.split(",")]
for m in maps:
    for st in seats:
        for o in opps:
            for sd in seeds:
                for a in arms:
                    print(a, o, m, st, sd)
