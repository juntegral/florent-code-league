#!/usr/bin/env python3
"""python3 -I experiments/2026-11-30-tiebreak/harv.py DECODED.json ... : per-round harvester/Ti rows where the harvester gap changes."""
import json, sys
for f in sys.argv[1:]:
    d = json.load(open(f)); R = d["rounds"]; print(f.split("/")[-1], d["result"]["win_condition"])
    prev = None
    for i, r in enumerate(R):
        a, b = r["A"], r["B"]; h = (a["kinds"].get("harvester",0), b["kinds"].get("harvester",0))
        if prev is not None and h[0] - h[1] != prev: print("  idx", i, "harv a/b", h, "Ti a/b", a["titanium"], b["titanium"], "coll", a["titanium_collected"], b["titanium_collected"])
        prev = h[0] - h[1]
    r = R[-1]; print("  last harv a/b", r["A"]["kinds"].get("harvester",0), r["B"]["kinds"].get("harvester",0), "stock", r["A"]["titanium"], r["B"]["titanium"])
