#!/usr/bin/env python3
"""Usage: python3 -I summ.py OUT_JSON  -> markdown tables (per game, per map x TF seat)."""
import json, sys
from collections import defaultdict
o = json.load(open(sys.argv[1]))
f = lambda x: "-" if x is None else str(x)  # noqa: E731
print("| map | TF seat | gid8 | us | TF launchers | throws | chains E/R/O | TF h5 (walk-cf) | us h5 | TF h10 (walk-cf) | us h10 | harv<=150 TF/us | thrown harv | gain sum |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
agg = defaultdict(list)
for g in sorted(o, key=lambda g: (g["map"], g["tf"], g["gid"])):
    L = sum(b["launchers"] for b in g["builders"]); T = sum(b["throws"] for b in g["builders"])
    c = {"ECON": 0, "RAID": 0, "OTHER": 0}
    for b in g["builders"]:
        for ch in b["chains"]:
            c[ch["cls"]] += 1
    th = [a for a in g["tf_h"] if a["thrown"] and a["r"] <= 150]
    gain = sum(a["gain"] for a in th)
    print("| %s | %s | %s | %s | %d | %d | %d/%d/%d | %s (%s) | %s | %s (%s) | %s | %d/%d | %d | %d |" % (
        g["map"], g["tf"], g["gid"][:8], g["us"], L, T, c["ECON"], c["RAID"], c["OTHER"], f(g["tf_h5"]), f(g["tf_h5_cf"]),
        f(g["us_h5"]), f(g["tf_h10"]), f(g["tf_h10_cf"]), f(g["us_h10"]), g["tf_harv150"], g["us_harv150"], len(th), gain))
    agg[g["map"]].append((g, L, T, c, th, gain))
print()
print("| map | games | TF launchers/game | econ chains | raid chains | thrown harv<=150 (econ-chain) | mean gain/thrown harv (rounds) | TF h10 minus cf |")
print("|---|---|---|---|---|---|---|---|")
tot = [0] * 6
for m in sorted(agg):
    v = agg[m]
    n = len(v); L = sum(x[1] for x in v); ec = sum(x[3]["ECON"] for x in v); rc = sum(x[3]["RAID"] for x in v)
    th = [a for x in v for a in x[4]]; thE = [a for a in th if a.get("chain_cls") == "ECON"]
    gains = [a["gain"] for a in th]
    d10 = [g["tf_h10_cf"] - g["tf_h10"] for x in v for g in [x[0]] if g["tf_h10"] and g["tf_h10_cf"]]
    print("| %s | %d | %.1f | %d | %d | %d (%d) | %.1f | %s |" % (m, n, L / n, ec, rc, len(th), len(thE),
          (sum(gains) / len(gains)) if gains else 0, ("%.1f" % (sum(d10) / len(d10))) if d10 else "-"))
    for i, x in enumerate((n, L, ec, rc, len(th), sum(gains))):
        tot[i] += x
print("\nTOTAL games %d launchers %d econ-chains %d raid-chains %d thrown-harv<=150 %d gain-sum %d" % tuple(tot))
