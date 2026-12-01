#!/usr/bin/env python3
"""Pair NEW games with BASE games over several run85.py result files. lam.size changes nothing until a builder's threat
class changes (an rstar-cls mark): NEW games without one are taken as their own BASE pair (checked on every such game
that has a real BASE run: the identity line). Writes OUT (input of summ85.py).
  python3 -I merge85.py OUT NEW BASE RES.jsonl ..."""
import json
import sys

out_p, new_b, base_b = sys.argv[1:4]
G = [json.loads(l) for f in sys.argv[4:] for l in open(f) if l.strip()]
G = [g for g in G if "map" in g]
new = {(g["map"], g["seed"], g["us"], g["opp"]): g for g in G if g["bot"] == new_b}
base = {(g["map"], g["seed"], g["us"], g["opp"]): g for g in G if g["bot"] == base_b}
same = diff = 0
out = []
for k, n in sorted(new.items()):
    b = base.get(k)
    if not n.get("cls_n") and b is not None:
        if (b["win"], b["turns"], b["ti"]) == (n["win"], n["turns"], n["ti"]):
            same += 1
        else:
            diff += 1
            print("DIFF without a class change", k, b["ti"], n["ti"])
    if b is None and not n.get("cls_n"):
        b = dict(n, bot=base_b, hold={}, cls_n=0, cls=[], inferred=True)
    if b is not None:
        out += [n, b]
    else:
        print("no base", k)
open(out_p, "w").write("".join(json.dumps(g) + "\n" for g in out))
print("identity (no class change, real base run): %d same, %d different; %d pairs" % (same, diff, len(out) // 2))
