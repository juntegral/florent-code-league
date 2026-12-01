"""Finish conversion: when T first hits O's core (O's onset), how often T then kills it, and how long it takes.
Usage: python3 -I experiments/2026-11-29-fluid-strategy/convert.py > experiments/2026-11-29-fluid-strategy/convert.txt
From fluid_sides.jsonl: the O row of the same game gives O's onset (T's first hit), O's window/guard at that onset.
Also: T's opponent = Clankers games, T's win share and how (the turretless opponent)."""
import json
import os
from statistics import median
HERE = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(os.path.join(HERE, "fluid_sides.jsonl"))]
by = {(r["gid"], r["seat"]): r for r in R}
print("%-14s %5s %7s %8s %10s %10s" % ("T(att)", "hits", "kills", "conv", "hit->kill", "conv|win"))
for t in ["Clankers", "Pantheon", "Merch Trader", "Fable Maximus", "TF", "O(1)", "Erebus", "us"]:
    rows = []
    for r in R:
        if r["team"] != t:
            continue
        o = by.get((r["gid"], "B" if r["seat"] == "A" else "A"))
        if o and o["onset_r"] is not None:
            rows.append((r, o))
    k = [(r, o) for r, o in rows if r["won"] and r["cond"] == "core_destroyed"]
    dur = [r["rounds"] - o["onset_r"] for r, o in k]
    w = [(r, o) for r, o in rows if o.get("onset_window")]
    kw = [x for x in w if x[0]["won"] and x[0]["cond"] == "core_destroyed"]
    print("%-14s %5d %7d %7d%% %10s %10s" % (t, len(rows), len(k), round(100 * len(k) / max(1, len(rows))),
                                           median(dur) if dur else None, "%d/%d" % (len(kw), len(w))))
print("conv = kills / games where T hit O's core; hit->kill = median rounds from T's first hit to the end (kills only);")
print("conv|win = kills / hits that started while O was in the window (Ti < 70, no O guard r2<=64).")
print("\nvs Clankers (T = other teams): T's results")
for t in ["Pantheon", "Merch Trader", "Fable Maximus", "TF", "O(1)", "Erebus", "us"]:
    q = [r for r in R if r["team"] == t and r["opp"] == "Clankers"]
    if q:
        print("   %-14s n=%3d won %3d (kill %3d)" % (t, len(q), sum(r["won"] for r in q),
                                                   sum(r["won"] and r["cond"] == "core_destroyed" for r in q)))
