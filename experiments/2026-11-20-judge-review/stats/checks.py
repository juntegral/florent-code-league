#!/usr/bin/env python3
"""Small checks: h (window length) in spike-cell rows, rows with h != 25 elsewhere (and whether base h == alt h),
spike-cell R values (< 80), and the t-table value judge.py uses for df 22.
  python3 -I experiments/2026-11-20-judge-review/stats/checks.py"""
import json, os
J = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "2026-11-20-judge")
rows = [json.loads(l) for l in open(os.path.join(J, "rows.jsonl")) if l.strip()]
sp = [r for r in rows if r["cell"] == "spike_chain_core<r80"]
print("spike rows %d, h values %s, base h == alt h in all: %s" % (
    len(sp), sorted(set((r["base"]["h"], r["alt_m"]["h"]) for r in sp)), all(r["base"]["h"] == r["alt_m"]["h"] for r in sp)))
print("spike games %d, R values %s" % (len(set(r["gid"] for r in sp)), sorted(set((r["R"]) for r in sp))))
short = [r for r in rows if r["base"]["h"] != 25 or r["alt_m"]["h"] != 25]
print("rows with h != 25: %d, of them base h != alt h: %d, cells: %d" % (
    len(short), sum(1 for r in short if r["base"]["h"] != r["alt_m"]["h"]), len(set(r["cell"] for r in short))))
