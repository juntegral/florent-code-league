#!/usr/bin/env python3
"""arg12 review: building value killed by the top-10 teams' FIRST offensive spike per side (<= r150, contact_at_birth, not oresund)
in top-10 vs top-10 games (experiments/2026-11-26-topteam-count/rows_b.jsonl.gz; committed rows, no decode), set against the spike's
own cost. Victim scale is not in the rows; the attacker's scale (cost / 20) stands in (model). Flow cut is not in the rows, so this is
the building half of 7.3's gain only (a lower bound of the gain). Kills counted within b+9 and within b+40.
Usage: python3 -I experiments/2026-11-27-arg12-review/topbld.py > experiments/2026-11-27-arg12-review/topbld_log.txt"""
import gzip
import json
import os
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(os.path.dirname(HERE), "2026-11-26-topteam-count", "rows_b.jsonl.gz")
BASE = {"conveyor": 3, "splitter": 6, "harvester": 20, "barrier": 3, "mine": 6}
rows = [json.loads(l) for l in gzip.open(P, "rt")]
out = []
for r in rows:
    if r["map"] == "oresund":
        continue
    offs = sorted((s for s in r["spikes"] if s.get("contact_at_birth") and s["b"] <= 150), key=lambda s: s["b"])
    if not offs:
        continue
    s = offs[0]
    sc = s["cost"] / 20.0
    v9 = sum(BASE.get(k[0], 0) * sc for k in s["kills"] if k[2] <= s["b"] + 9)
    v40 = sum(BASE.get(k[0], 0) * sc for k in s["kills"] if k[2] <= s["b"] + 40)
    out.append((r["team_name"], s["cost"], v9, v40, s.get("b_age"), s.get("d_own")))
print("$ python3 -I experiments/2026-11-27-arg12-review/topbld.py")
print("first offensive spikes (top-10 vs top-10, not oresund, <= r150): %d" % len(out))
print("median spike cost %.0f, median building value killed by b+9 %.1f, by b+40 %.1f" % (
    st.median(o[1] for o in out), st.median(o[2] for o in out), st.median(o[3] for o in out)))
print("building value by b+40 >= spike cost: %d/%d" % (sum(1 for o in out if o[3] >= o[1]), len(out)))
print("building value by b+40 >= spike cost + 15 (mult, median of costmirror): %d/%d" % (sum(1 for o in out if o[3] >= o[1] + 15), len(out)))
print("median placer distance from own core at b (d_own) %s" % st.median(o[5] for o in out if o[5] is not None))
