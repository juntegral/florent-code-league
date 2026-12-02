#!/usr/bin/env python3
"""Does an opponent's builder walk round our hidden mines? Server games since MINV (ops/scoreboard_rows.jsonl, replays
only; match_info never read). Per opponent: 'detour' = a builder stood orthogonally beside a live mine of ours and within
its next 3 steps reached a tile beyond the mine on the same line (m + (m - p)) without stepping on m; 'death' = an
enemy builder whose last tile is one of our mine tiles in the round the mine went (walked, not thrown: the step before
was orthogonally adjacent). python3 -I minedetour.py REPLAYDIR MINV OPP [OPP...]"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

rep, minv = sys.argv[1], int(sys.argv[2])
opps = sys.argv[3:]
seen = set()
tot = {o: Counter() for o in opps}
for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl")):
    r = json.loads(l)
    v = r.get("version") or 0
    if v < minv or r.get("opp") not in opps or "result" not in r or r["gid"] in seen:
        continue
    seen.add(r["gid"])
    p = os.path.join(rep, r["gid"] + ".replay26")
    if not os.path.exists(p):
        continue
    d = D.decode(p, with_entities=True)
    us = r["seat"]
    th = "B" if us == "A" else "A"
    mines = [(lt["x"], lt["y"], lt["born"], lt["died"] if lt["died"] is not None else 10 ** 6)
             for lt in d["lifetimes"] if lt["team"] == us and lt["kind"] == "mine"]
    c = tot[r["opp"]]
    c["games"] += 1
    for lt in d["lifetimes"]:
        if lt["team"] != th or lt["kind"] != "builder_bot":
            continue
        path = [(lt["born"], lt["x"], lt["y"])] + [tuple(q) for q in lt.get("path", [])]
        for i, (t, x, y) in enumerate(path):
            for mx, my, b, dd in mines:
                if not (b < t < dd) or abs(mx - x) + abs(my - y) != 1:
                    continue
                c["beside"] += 1
                bx, by = 2 * mx - x, 2 * my - y
                nxt = path[i + 1:i + 4]
                if any((q[1], q[2]) == (mx, my) for q in nxt):
                    c["onto"] += 1
                elif any((q[1], q[2]) == (bx, by) for q in nxt):
                    c["detour"] += 1
for o in opps:
    print(o, dict(tot[o]))
