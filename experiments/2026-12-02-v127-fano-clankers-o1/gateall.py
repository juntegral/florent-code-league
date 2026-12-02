#!/usr/bin/env python3
"""Every fano server game with a replay (all opponents, all versions): would the v127 gates open? Seat B: an enemy
builder within r2 2 of (10,7) in rounds 10-13; seat A: within r2 2 of (8,6) in rounds 4-6 (positions from the replay,
whatever our version played). Per opponent and seat: games, games that would open, our W-L in each group.
  python3 -I gateall.py REPLAYDIR"""
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

GATE = {"B": ((10, 7), 2, 10, 13), "A": ((8, 6), 2, 4, 6)}
rep = sys.argv[1]
seen = set()
tab = defaultdict(lambda: [0, 0, 0, 0])   # games, opened, W opened, W not opened
for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl")):
    r = json.loads(l)
    if r.get("map") != "fano" or "result" not in r or r["gid"] in seen:
        continue
    seen.add(r["gid"])
    p = os.path.join(rep, r["gid"] + ".replay26")
    if not os.path.exists(p):
        continue
    d = D.decode(p, with_entities=True)
    us = r["seat"]
    th = "B" if us == "A" else "A"
    (gx, gy), r2, a, b = GATE[us]
    op = False
    for lt in d["lifetimes"]:
        if lt["team"] != th or lt["kind"] != "builder_bot":
            continue
        for t, x, y in [(lt["born"], lt["x"], lt["y"])] + [tuple(q) for q in lt.get("path", [])]:
            if a <= t <= b and (x - gx) ** 2 + (y - gy) ** 2 <= r2:
                op = True
    k = (r.get("opp"), us)
    tab[k][0] += 1
    if op:
        tab[k][1] += 1
        tab[k][2] += 1 if r["result"] == 1 else 0
    else:
        tab[k][3] += 1 if r["result"] == 1 else 0
for k in sorted(tab, key=lambda k: (k[1], str(k[0]))):
    g, o, wo, wn = tab[k]
    print("%-18s seat %s games %3d gate opens %3d (our W there %d) | not opened: our W %d" % (k[0], k[1], g, o, wo, wn))
