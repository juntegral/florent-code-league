#!/usr/bin/env python3
"""v63: shortest builder walk between two tiles at round R of a decoded replay (tools/replay/decode.py --entities):
tiles that are not wall/pit and hold no harvester/core/barrier/turret at R (conveyors, splitters walkable).
Prints the tiles of the walk after the start, as JSON.
  python3 -I path.py DEC.json R X0 Y0 X1 Y1"""
import json
import sys
from collections import deque

d = json.load(open(sys.argv[1]))
R, x0, y0, x1, y1 = (int(v) for v in sys.argv[2:7])
h = d["header"]
W, H = h["width"], h["height"]
env = [[int(c) for c in row] for row in h["rows"]]
occ = {}
for e in d["lifetimes"]:
    if e["kind"] == "builder_bot" or not (e["born"] <= R and (e["died"] is None or e["died"] > R)):
        continue
    cells = [(e["x"] + dx, e["y"] + dy) for dx in (0, 1) for dy in (0, 1)] if e["kind"] == "core" else [(e["x"], e["y"])]
    for c in cells:
        occ[c] = e["kind"]


def walk(p):
    return 0 <= p[0] < W and 0 <= p[1] < H and env[p[1]][p[0]] in (0, 2, 4) and occ.get(p) in ("conveyor", "splitter", None)


prev = {(x0, y0): None}
q = deque([(x0, y0)])
while q:
    p = q.popleft()
    if p == (x1, y1):
        break
    for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        n = (p[0] + dx, p[1] + dy)
        if n not in prev and walk(n):
            prev[n] = p
            q.append(n)
out = []
p = (x1, y1) if (x1, y1) in prev else None
while p is not None and p != (x0, y0):
    out.append(p)
    p = prev[p]
print(json.dumps(out[::-1]))
