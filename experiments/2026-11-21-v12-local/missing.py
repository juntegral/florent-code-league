#!/usr/bin/env python3
"""Print the games of a rungames.py grid (BOTS_A BOTS_B MAPS SEEDS, both seats) that a rows file does not hold yet, as
rungames.py SPEC arguments (botA,botB,map,seed). Used to finish a grid that was stopped (checks.sh a, 13.2).
  python3 -I missing.py ROWS.jsonl BOTS_A BOTS_B MAPS SEEDS"""
import json
import sys

have = set()
for l in open(sys.argv[1]):
    r = json.loads(l)
    have.add((r["a"], r["b"], r["map"], r["seed"]))
A, B, M, S = (x.split(",") for x in sys.argv[2:6])
out = []
for m in M:
    for s in S:
        for a in A:
            for b in B:
                for spec in ((a, b, m, int(s)), (b, a, m, int(s))):
                    if spec not in have and spec not in out:
                        out.append(spec)
print(" ".join("%s,%s,%s,%d" % x for x in out))
