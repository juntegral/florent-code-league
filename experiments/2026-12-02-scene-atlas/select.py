#!/usr/bin/env python3
"""Scene atlas: choose games per team. Usage: python3 -I select.py TEAM OUT_JSON MIN_PER_CELL [MINV]
All rows with version >= MINV (default 80), plus the newest older rows until each (map, our seat) cell has
MIN_PER_CELL games. Rows from ops/scoreboard_rows.jsonl (seat = our seat)."""
import collections
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
team, out, k = sys.argv[1], sys.argv[2], int(sys.argv[3])
minv = int(sys.argv[4]) if len(sys.argv) > 4 else 80
rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
rows = [r for r in rows if r.get("opp") == team and "gid" in r]
cell = collections.defaultdict(list)
for r in rows:
    cell[(r["map"], r["seat"])].append(r)
sel = []
for c, rr in sorted(cell.items()):
    rr.sort(key=lambda r: (-r["version"], r["gid"]))
    new = [r for r in rr if r["version"] >= minv]
    old = [r for r in rr if r["version"] < minv]
    take = new + old[:max(0, k - len(new))]
    sel += take
    print(c, len(new), len(take), "v%d-%d" % (min(r["version"] for r in take), max(r["version"] for r in take)))
json.dump(sel, open(out, "w"))
print(len(sel))
