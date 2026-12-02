#!/usr/bin/env python3
"""v141 job lists: python3 -I jobs141.py OUT.txt SEED_FROM SEED_TO ARM [ARM...]  (CM arms only on sognefjord cells)."""
import sys

CELLS = {("sognefjord", "A"): ["pup:tf84a_sognefjord_A", "pup:tf88a_sognefjord_A", "pup:clk87a_sognefjord_A",
                               "pup:clk88a_sognefjord_A"],
         ("sognefjord", "B"): ["pup:tf85b_sognefjord_B", "pup:tf88b_sognefjord_B", "pup:clk71b_sognefjord_B"],
         ("hallands", "B"): ["pup:fab87_hallands_B", "pup:tf88_hallands_B", "pup:clk85_hallands_B"]}
ARCH = ["rusht", "cutt", "mirror", "spiker", "sentry"]

out, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
arms = sys.argv[4:]
lines = []
for s in range(a, b + 1):
    for (m, seat), pups in CELLS.items():
        for o in pups + ARCH:
            for us in arms:
                if us.startswith("CM") and m != "sognefjord":
                    continue
                lines.append("%s %s %s %s %d" % (us, o, m, seat, s))
open(out, "w").write("\n".join(lines) + "\n")
print(len(lines))
