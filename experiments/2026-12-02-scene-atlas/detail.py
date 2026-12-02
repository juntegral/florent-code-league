#!/usr/bin/env python3
"""Scene atlas: full examples of chosen clusters. Usage: python3 -I detail.py SCENES_JSON CELL KIND X,Y [R]
Prints every cluster of KIND at tile X,Y (Chebyshev <= 1) in CELL (map|their seat), nearest round R first,
with full match ids, versions and results of up to 3 examples."""
import json
import sys

d = json.load(open(sys.argv[1]))
c = d[sys.argv[2]]
kind = sys.argv[3]
x, y = map(int, sys.argv[4].split(","))
r = int(sys.argv[5]) if len(sys.argv) > 5 else 0
cl = [k for k in c["clusters"] if k["kind"] == kind and max(abs(k["tile"][0] - x), abs(k["tile"][1] - y)) <= 1]
cl.sort(key=lambda k: abs(k["r_med"] - r))
for k in cl[:2]:
    print(kind, tuple(k["tile"]), "r%d [%d-%d]" % (k["r_med"], k["r_min"], k["r_max"]), "%d/%d" % (k["games"], k["N"]),
          "W_with", k["w_with"], "W_without %d/%d" % (k["w_without"], k["N_without"]), k["per_game"], k["how"])
    for e in k["ex"]:
        print("   ", e[0], "g%d r%d v%s res_us %s" % (e[1], e[2], e[3], e[4]), json.dumps(e[5])[:200])
