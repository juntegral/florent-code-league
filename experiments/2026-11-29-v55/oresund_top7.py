"""oresund_top7.py: what the top-7 teams do on oresund (server games of experiments/2026-11-29-top7-study/sides.jsonl, already
filtered by that study's holdout check): one row per distinct (team, seat, final Ti) opening, with the harvester birth rounds,
belts at r100, builders, stock, harvester builds (each pulse = one build) and wins.
  python3 -I experiments/2026-11-29-v55/oresund_top7.py"""
import json
import os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "..", "2026-11-29-top7-study", "sides.jsonl")
rows = [json.loads(l) for l in open(P)]
o = [r for r in rows if r.get("map") == "oresund"]
g = defaultdict(list)
for r in o:
    g[(r["team"], r["ti_coll_end"])].append(r)
print("oresund sides", len(o), "games", len(set(r["gid"] for r in o)))
print("team          Ti1000 n  W  births(8 Ti harvesters)            sum  belts100 bots harvbuilds  stock50 stock400  coll50 coll200")
for (team, ti), rs in sorted(g.items(), key=lambda kv: -kv[0][1]):
    r = rs[0]
    b = r["ti_harv_born_r"][:8]
    print("%-13s %6d %2d %2d  %-36s %4d %8s %4d %10d %8s %8s %7s %7s" % (
        team[:13], ti, len(rs), sum(1 for x in rs if x["won"]), b, sum(b), r["flow"]["100"]["belts"],
        r["built"].get("builder_bot", 0), r["built"].get("harvester", 0), r["ti_bank_at"]["50"], r["ti_bank_at"]["400"],
        r["ti_coll_at"]["50"], r["ti_coll_at"]["200"]))
nm = sum(1 for r in o if r["spikes_built"] or r["mines"] or r["sentinel"]["n"] or r["gunner"]["n"] or r["launcher"]["n"])
print("sides with any spike/mine/sentinel/gunner/launcher:", nm, "of", len(o))
print("conds:", sorted(set(r["cond"] for r in o)))
