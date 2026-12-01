#!/usr/bin/env python3
"""End-state probe for end.dump (docs/build-v74-endgame-harvesters-2026-11-30.md): from a decoded replay (decode.py
--entities), the free ore tiles at round R (no live building), each live builder of TEAM at round R, its walk distance
(BFS over tiles with no wall / void / live blocking building at R) to the nearest stand tile beside a free ore tile, and the
harvester count / stock of both teams at the last round.
  python3 -I experiments/2026-11-30-v74-enddump/ana.py DECODED.json TEAM [R ...]"""
import json
import sys
from collections import deque

d = json.load(open(sys.argv[1]))
team = sys.argv[2]
Rs = [int(a) for a in sys.argv[3:]] or [950, 983, 995]
H = d["header"]
W, Hh = H["width"], H["height"]
rows = [[int(c) for c in row] for row in H["rows"]]
L = d["lifetimes"]
PASS = ("conveyor", "splitter", "mine", "builder_bot")


def alive(e, r):
    return e["born"] <= r and (e["died"] is None or e["died"] > r)


def pos_at(e, r):
    x, y = e["x"], e["y"]
    for t, px, py in e.get("path", []):
        if t <= r:
            x, y = px, py
    return x, y


last = d["rounds"][-1]
print("last round harvesters A/B", last["A"]["kinds"].get("harvester", 0), last["B"]["kinds"].get("harvester", 0),
      "stock", last["A"]["titanium"], last["B"]["titanium"], d["result"]["win_condition"])
for R in Rs:
    occ = {}
    for e in L:
        if e["kind"] in ("builder_bot",) or not alive(e, R):
            continue
        occ[(e["x"], e["y"])] = e["kind"]
        if e["kind"] == "core":
            for dx in (0, 1):
                for dy in (0, 1):
                    occ[(e["x"] + dx, e["y"] + dy)] = "core"
    ore = [(x, y) for y in range(Hh) for x in range(W) if rows[y][x] in (2, 4)]
    free = [t for t in ore if t not in occ]
    print("R", R, "ore", len(ore), "free", len(free), sorted(free))

    def ok(t):
        x, y = t
        if not (0 <= x < W and 0 <= y < Hh) or rows[y][x] in (1, 5):
            return False
        k = occ.get(t)
        return k is None and rows[y][x] not in (2, 4) or k in ("conveyor", "splitter", "mine", "core")
    stands = {}
    for (x, y) in free:
        for t in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if ok(t):
                stands.setdefault(t, []).append((x, y))
    for e in L:
        if e["kind"] != "builder_bot" or e["team"] != team or not alive(e, R):
            continue
        s = pos_at(e, R)
        dist = {s: 0}
        q = deque([s])
        best = []
        while q:
            u = q.popleft()
            if u in stands:
                best.append((dist[u], u, stands[u]))
                if len(best) >= 4:
                    break
            for v in ((u[0] + 1, u[1]), (u[0] - 1, u[1]), (u[0], u[1] + 1), (u[0], u[1] - 1)):
                if v not in dist and ok(v):
                    dist[v] = dist[u] + 1
                    q.append(v)
        print("  builder", e["id"], "born", e["born"], "died", e["died"], "at", s, "nearest stands", best)
