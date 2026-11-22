#!/usr/bin/env python3
"""Review O5: how many duel targets line.duel2 (in core vision) and line.duel3 (out of it) would have per game, and how
many come before the first round with ammo >= 24 (a proxy for stock < depart_volt 60, when _pay_ok checks only the
price, bots/v12/linedef.py:88-97). From S5/scan5_games.jsonl (no replay opened). Target = a touch spike whose line stood
when it was placed (t0 == born); each placed duel spike adds +10% to the team-wide cost scale (doc:1334, R-SCALE-01)
while it stands (5.2 item 5 keeps it).
  python3 -I experiments/2026-11-22-selection-5/review/duel_load.py > experiments/2026-11-22-selection-5/review/duel_load.txt"""
import json
import os
import statistics
HERE = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(os.path.join(HERE, "..", "scan5_games.jsonl"))]
print("$ python3 -I experiments/2026-11-22-selection-5/review/duel_load.py")
print("%-30s %5s | %-18s %-18s %-18s | %-22s" % ("group", "games", "vis tgt med/p90/max", "out tgt med/p90/max",
      "both pre-ammo24 med/p90/max", "games with >=5 pre-ammo24 targets"))


def q(xs):
    xs = sorted(xs)
    if not xs:
        return "-"
    return "%s/%s/%s" % (statistics.median(xs), xs[int(0.9 * (len(xs) - 1))], xs[-1])


for pop in ("band", "top8"):
    for opp in [None] + sorted(set(r["opp"] for r in R if r["pop"] == pop)):
        for won in (None, True):
            X = [r for r in R if r["pop"] == pop and r["tag"] in ("v11", "v4d") and (opp is None or r["opp"] == opp)
                 and (won is None or r["won"])]
            X = [r for r in X if r["touch"]]
            if not X:
                continue
            vis = [sum(1 for t in r["touch"] if t[3] and t[4] == t[0]) for r in X]
            out = [sum(1 for t in r["touch"] if not t[3] and t[4] == t[0]) for r in X]
            pre = [sum(1 for t in r["touch"] if t[4] == t[0] and (r["ammo24"] is None or t[0] < r["ammo24"])) for r in X]
            print("%-30s %5d | %-18s %-18s %-18s | %d" % ("%s cur %s %s" % (pop, (opp or "all")[:16], "won" if won else "any"),
                  len(X), q(vis), q(out), q(pre), sum(1 for k in pre if k >= 5)))
print("EXIT lines: none")
