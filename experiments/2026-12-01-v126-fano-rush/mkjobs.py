#!/usr/bin/env python3
"""Write a jobs file: python3 -I mkjobs.py OUT ARMS SEEDS OPP:SEAT [OPP:SEAT ...]
ARMS comma list of folders under SCRATCH/up, SEEDS e.g. 1-6, OPP pup:<slug> | rusht | cutt | mirror | spiker | sentry."""
import sys

out, arms, seeds = sys.argv[1], sys.argv[2].split(","), sys.argv[3]
a, b = (int(x) for x in seeds.split("-")) if "-" in seeds else (int(seeds), int(seeds))
with open(out, "w") as f:
    for s in range(a, b + 1):
        for o in sys.argv[4:]:
            opp, seat = o.rsplit(":", 1)
            mp = "fano"
            if "@" in seat:
                seat, mp = seat.split("@")
            for arm in arms:
                f.write("%s %s %s %s %d\n" % (arm, opp, mp, seat, s))
