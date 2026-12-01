#!/usr/bin/env python3
"""Server record per (map, seat, opponent) from ops/scoreboard_rows.jsonl, version >= MINV (us W-L, mean r100 / end Ti
collected is not in the rows, so: wins, losses, win conditions).  python3 -I cellrec.py MINV MAP [MAP...]"""
import json
import os
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
minv = int(sys.argv[1])
maps = set(sys.argv[2:])
rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
seen = set()
rec = defaultdict(lambda: [0, 0, []])
for r in rows:
    v = r.get("version") or r.get("ver") or 0
    k = (r.get("match_id"), r.get("game"), r.get("gid"))
    if v < minv or r.get("map") not in maps or k in seen or "result" not in r:
        continue
    seen.add(k)
    c = rec[(r["map"], r["seat"], r.get("opp"))]
    c[0 if r["result"] == 1.0 else 1] += 1
    c[2].append("v%d%s%s/r%d" % (v, "W" if r["result"] == 1 else "L", r["cond"][:4], r["rounds"]))
for k in sorted(rec):
    w, l, xs = rec[k]
    print("%-10s %s %-14s %2d-%-2d %s" % (k[0], k[1], k[2], w, l, " ".join(xs[-8:])))
