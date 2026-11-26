#!/usr/bin/env python3
"""Count (no verdict): in our games vs top-10 (lever3 group a), split by win condition, the connected_ti ratio at r100
and r150 and the end round. Question from the direction check (ops/direction/2026-11-26.md, CK[H]): are core-destroyed
losses a separate mechanism, or do they follow an economy deficit?"""
import json, os
from collections import defaultdict, Counter
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
rows = [json.loads(l) for l in open(os.path.join(ROOT, "experiments/2026-11-26-lever-count/lever3_rows.jsonl"))]
g = defaultdict(dict)
for r in rows:
    if r["group"] == "a":
        g[(r["match_id"], r["game"])][r["side"]] = r
def b(x):
    return "<0.8" if x < 0.8 else ("0.8-1.25" if x <= 1.25 else ">1.25")
out = defaultdict(lambda: defaultdict(Counter)); ends = defaultdict(list)
for (m, gm), sides in g.items():
    if len(sides) != 2:
        continue
    us = [s for s in sides.values() if s["is_us"]][0]; them = [s for s in sides.values() if not s["is_us"]][0]
    f = json.load(open(os.path.join(ROOT, "ops/features/%s_%d.json" % (m, gm))))
    key = ("W" if us["won"] else "L", f["win_condition"])
    ends[key].append(f["rounds"])
    for R in ("100", "150"):
        if R in us["R"] and R in them["R"]:
            out[key][R][b((us["R"][R]["connected_ti"] + .5) / (them["R"][R]["connected_ti"] + .5))] += 1
        else:
            out[key][R]["ended<R"] += 1
for key in sorted(out, key=lambda k: -len(ends[k])):
    e = sorted(ends[key]); med = e[len(e) // 2]
    print(key, "games", len(e), "median end round", med, "| r100", dict(out[key]["100"]), "| r150", dict(out[key]["150"]))
