#!/usr/bin/env python3
"""Rows whose baseline and alternative windows differ in length (h), all cells; for the spike cell, effect of
dropping them or truncating, on local_guard / home_clear losses.
  python3 -I experiments/2026-11-20-judge-review/stats/unequal_h.py"""
import json, os
J = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "2026-11-20-judge")
rows = [json.loads(l) for l in open(os.path.join(J, "rows.jsonl")) if l.strip()]
br = [json.loads(l) for l in open(os.path.join(J, "branches.jsonl")) if l.strip()]
for r in rows:
    if r["base"]["h"] != r["alt_m"]["h"]:
        o = [b for b in br if b["gid"] == r["gid"] and b["R"] == r["R"] and b["alt"] == r["alt"]][0]
        print("%-45s %-12s %s R%d base h %d alt h %d | base losses %d alt losses %d | diverged_at %s" % (
            r["cell"][:45], r["alt"], r["gid"], r["R"], r["base"]["h"], r["alt_m"]["h"], r["base"]["losses"],
            r["alt_m"]["losses"], o.get("diverged_at")))
for alt in ("local_guard", "home_clear"):
    sp = [r for r in rows if r["cell"] == "spike_chain_core<r80" and r["alt"] == alt]
    keep = [r for r in sp if r["base"]["h"] == r["alt_m"]["h"]]
    d = [r["base"]["losses"] - r["alt_m"]["losses"] for r in keep]
    print("%s spike cell: %d of %d rows with equal h; losses mean diff (base - alt) on those %.3f" % (
        alt, len(keep), len(sp), sum(d) / float(len(d))))
