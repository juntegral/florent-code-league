#!/usr/bin/env python3
"""Tally run69.py results: per game line (map, our seat, arm vs opp: W/L, turns, cond, our Ti, the plan's marks, finishing
sentinels, first enemy-core hit), then per arm and opponent the wins, core kills, and safety totals.
  python3 -I tally.py ARMS(comma) RES.jsonl..."""
import json
import sys
from collections import defaultdict

arms = sys.argv[1].split(",")
rows = [json.loads(l) for f in sys.argv[2:] for l in open(f) if l.strip()]
tot = defaultdict(lambda: [0, 0, 0, 0])
safe = {"exit": 0, "tb": 0, "err": 0, "over10": 0, "tle": 0, "n": 0}
for r in rows:
    safe["n"] += 1
    safe["exit"] += r["exit"] != 0
    safe["tb"] += r.get("tb", 0)
    safe["tle"] += r.get("tle", 0)
    for t in "AB":
        safe["err"] += r.get("err", {}).get(t, 0)
        safe["over10"] += r.get("over10", {}).get(t, 0)
    for us in "AB":
        me = r[us].split("/")[-1]
        if me not in arms:
            continue
        th = "B" if us == "A" else "A"
        opp = r[th].split("/")[-1]
        w = r.get("winner") == us
        kill = w and r.get("cond") == "core_destroyed"
        k = tot[(me, opp)]
        k[0] += 1
        k[1] += w
        k[2] += kill
        k[3] += r.get("ti" + us, 0)
        print("%-10s %s %-8s vs %-8s %s r%-4s %-15s ti %6s/%-6s marks %s fin %s hit %s" % (
            r["map"], us, me, opp, "W" if w else "L", r.get("turns"), r.get("cond"), r.get("ti" + us), r.get("ti" + th),
            r.get("m" + us), r.get("fin" + us), r.get("hit" + us)))
for (me, opp), (n, w, kl, ti) in sorted(tot.items()):
    print("TOTAL %-8s vs %-8s %d/%d won, %d core kills, mean Ti %d" % (me, opp, w, n, kl, ti // max(n, 1)))
print("SAFETY", safe)
