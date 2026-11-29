"""Table of killers.jsonl: how each team kills cores (core_destroyed wins).
Usage: python3 -I experiments/2026-11-29-top7-study/killers_table.py"""
import collections
import json
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
by = collections.defaultdict(list)
for l in open(os.path.join(HERE, "killers.jsonl")):
    r = json.loads(l)
    by[r["team"]].append(r)
for t, L in sorted(by.items()):
    sh = collections.Counter()
    for r in L:
        sh.update(r["shots_at_core"])
    first = collections.Counter(r["turrets_near_at_first"][0][0] if r["turrets_near_at_first"] else "none" for r in L)
    d = collections.Counter(x[1] for r in L for x in r["turrets_near_at_first"])
    dt = collections.Counter(k for r in L for k in r["def_turrets_near_core_at_first"])
    print("%-14s kills %3d  first core dmg r%s  kill r%s  shots at core %s  first turret %s  turrets near (<=6) at first dmg med %s, "
          "Chebyshev %s  ammo at first dmg med %s  defender Ti stock med %s  defender gunner/sentinel near its core %s" % (
              t, len(L), statistics.median([r["first_core_dmg_r"] for r in L]), statistics.median([r["kill_r"] for r in L]), dict(sh),
              dict(first), statistics.median([len(r["turrets_near_at_first"]) for r in L]), dict(sorted(d.items())),
              statistics.median([r["ammo_at_first"] for r in L]), statistics.median([r["def_ti_stock_at_first"] for r in L]),
              "%d of %d games" % (sum(1 for r in L if r["def_turrets_near_core_at_first"]), len(L))))
