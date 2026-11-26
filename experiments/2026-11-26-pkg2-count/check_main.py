#!/usr/bin/env python3
"""Main-session recount from count_rows.jsonl.gz (independent of agg.py): r150 harvesters alive per side and our
harvesters lost by cause, our sides (group a, is_us) vs the same-game opponent."""
import gzip, json, os
from collections import defaultdict
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "count_rows.jsonl.gz")
rows = [json.loads(l) for l in gzip.open(p, "rt")]
print("keys at R150:", sorted(rows[0]["R"]["150"].keys()))
g = defaultdict(dict)
for r in rows:
    if r["group"] == "a":
        g[(r["match_id"], r["game"])][r["is_us"]] = r
n = 0; alive = [0, 0]; lost = defaultdict(lambda: [0, 0])
for k, s in g.items():
    if True not in s or False not in s or "150" not in s[True]["R"] or "150" not in s[False]["R"]:
        continue
    n += 1
    for i, side in enumerate((True, False)):
        x = s[side]["R"]["150"]
        alive[i] += x.get("harv_alive", x.get("harvesters", 0))
        for c, v in (x.get("harv_lost_by_cause") or x.get("harv_lost") or {}).items():
            lost[c][i] += v
print("paired games", n)
print("harvesters alive per side: us %.2f opp %.2f" % (alive[0] / n, alive[1] / n))
for c, (a, b) in sorted(lost.items()):
    print("lost by %-14s us %.2f opp %.2f" % (c, a / n, b / n))
