"""Titanium stock held by each team (r100-r600, 50-round samples from fluid_sides.jsonl ti_series50); oresund out.
Usage: python3 -I experiments/2026-11-29-fluid-strategy/stock.py > experiments/2026-11-29-fluid-strategy/stock.txt
stock = median of the samples r100..r600 per game, then the median over games; hi = share of samples >= 200 Ti."""
import json
import os
from statistics import median
HERE = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(os.path.join(HERE, "fluid_sides.jsonl")) if '"oresund"' not in l]
print("%-14s %4s %8s %8s %8s" % ("T", "n", "stock", "hi>=200", "winRate"))
for t in ["Clankers", "Pantheon", "Merch Trader", "Fable Maximus", "TF", "O(1)", "Erebus", "us"]:
    rs = [r for r in R if r["team"] == t]
    per, allv = [], []
    for r in rs:
        s = r["ti_series50"][2:13]
        if s:
            per.append(median(s))
            allv += s
    print("%-14s %4d %8.0f %7d%% %7d%%" % (t, len(rs), median(per), round(100 * sum(v >= 200 for v in allv) / len(allv)),
                                        round(100 * sum(r["won"] for r in rs) / len(rs))))
