#!/usr/bin/env python3
"""From each spawn tile of TEAM's core (the ring around the 2x2 core), the walk distance at round R to the nearest stand
tiles beside a free ore tile (decoded replay with --entities; same passability as ana.py).
  python3 -I experiments/2026-11-30-v74-enddump/ring.py DECODED.json TEAM R"""
import json
import sys
from collections import deque

d = json.load(open(sys.argv[1]))
t = sys.argv[2]
R = int(sys.argv[3])
rows = [[int(c) for c in r] for r in d["header"]["rows"]]
W, H = d["header"]["width"], d["header"]["height"]
L = d["lifetimes"]
occ = {}
for e in L:
    if e["kind"] == "builder_bot" or not (e["born"] <= R and (e["died"] is None or e["died"] > R)):
        continue
    occ[(e["x"], e["y"])] = e["kind"]
    if e["kind"] == "core":
        for dx in (0, 1):
            for dy in (0, 1):
                occ[(e["x"] + dx, e["y"] + dy)] = "core"
core = [e for e in L if e["kind"] == "core" and e["team"] == t][0]
cx, cy = core["x"], core["y"]


def ok(p):
    x, y = p
    if not (0 <= x < W and 0 <= y < H) or rows[y][x] in (1, 5):
        return False
    k = occ.get(p)
    return (k is None and rows[y][x] not in (2, 4)) or k in ("conveyor", "splitter", "mine")


free = [(x, y) for y in range(H) for x in range(W) if rows[y][x] in (2, 4) and (x, y) not in occ]
ring = [(x, y) for x in range(cx - 1, cx + 3) for y in range(cy - 1, cy + 3)
        if not (cx <= x <= cx + 1 and cy <= y <= cy + 1) and ok((x, y))]
for s in ring:
    dist = {s: 0}
    q = deque([s])
    out = []
    while q:
        u = q.popleft()
        adj = [f for f in free if abs(f[0] - u[0]) + abs(f[1] - u[1]) == 1]
        if adj:
            out.append((dist[u], u, adj))
        if len(out) >= 3:
            break
        for v in ((u[0] + 1, u[1]), (u[0] - 1, u[1]), (u[0], u[1] + 1), (u[0], u[1] - 1)):
            if v not in dist and ok(v):
                dist[v] = dist[u] + 1
                q.append(v)
    print(s, out)
