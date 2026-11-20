#!/usr/bin/env python3
"""Scale of the local_guard loss reduction in titanium (model: base costs docs/florent-docs.md:1366-1376, scale ignored)
against the final titanium margins of the spike-cell server games; and the judge's inclusion of a truncated window.
Reads branch_tradeoffs.jsonl and outcome_rows_v5.jsonl of this folder.
  python3 -I experiments/2026-11-20-judge-review/metric/scale_check.py > scale_check.txt"""
import json
import os
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
C = {"conveyor": 3, "harvester": 20, "builder_bot": 30, "spike": 20}
B = [json.loads(l) for l in open(os.path.join(HERE, "branch_tradeoffs.jsonl"))]
O = {r["gid"]: r for r in (json.loads(l) for l in open(os.path.join(HERE, "outcome_rows_v5.jsonl")))}
for a in ("local_guard", "home_clear"):
    saved = [sum(C[k] * (r["none"]["lost_" + k] - r[a]["lost_" + k]) for k in C) for r in B]
    print("%s: titanium value of the avoided losses per game (model) mean %.1f, median %.1f, max %d" %
          (a, st.mean(saved), st.median(saved), max(saved)))
m = [O[r["gid"]]["final_margin"] for r in B]
tc = [O[r["gid"]]["final_margin"] for r in B if O[r["gid"]]["win_condition"] == "titanium_collected"]
print("spike-cell games %d: won %d; final titanium margin (ours - theirs) median %d, min %d, max %d" %
      (len(B), sum(O[r["gid"]]["won"] for r in B), st.median(m), min(m), max(m)))
print("  of which ended by titanium_collected at r1000: %d, margin median %d, closest %d" % (len(tc), st.median(tc), max(tc)))
print("  ended by core_destroyed: %d (won %d)" % (sum(1 for r in B if O[r["gid"]]["win_condition"] == "core_destroyed"),
      sum(1 for r in B if O[r["gid"]]["win_condition"] == "core_destroyed" and O[r["gid"]]["won"])))
tr = [(r["gid"], r["R"], r["none"]["h"], O[r["gid"]]["won"]) for r in B if r["none"]["h"] < 25]
print("windows shorter than 25 rounds kept in the judge's spike cell:", tr)
