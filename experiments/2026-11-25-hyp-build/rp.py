#!/usr/bin/env python3
"""Print the replay path of the rows_*.jsonl row whose entry, opponent, map and seat match (experiments/2026-11-25-hyp-build).
  python3 -I rp.py ROWS ENTRY OPP MAP SEAT"""
import json
import sys

rows, ent, opp, mp, seat = sys.argv[1:6]
for ln in open(rows):
    r = json.loads(ln)
    me, other = (r["a"], r["b"]) if seat == "A" else (r["b"], r["a"])
    if me.endswith("/" + ent) and opp in other and r["map"] == mp:
        print(r["replay_path"])
