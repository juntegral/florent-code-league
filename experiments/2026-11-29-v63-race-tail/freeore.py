#!/usr/bin/env python3
"""v63: free ore tiles at round R of a decoded replay (tools/replay/decode.py --entities), with the walking distance from
a builder tile (BFS over tiles that are not wall/pit and hold no harvester/core/barrier/turret at R; conveyors and
splitters are walkable) to the nearest tile orthogonally adjacent to the ore. Prints the closest N.
  python3 -I freeore.py DEC.json X Y [R=999] [N=12]"""
import json
import sys
from collections import deque

d = json.load(open(sys.argv[1]))
x0, y0 = int(sys.argv[2]), int(sys.argv[3])
R = int(sys.argv[4]) if len(sys.argv) > 4 else 999
N = int(sys.argv[5]) if len(sys.argv) > 5 else 12
h = d["header"]
W, H = h["width"], h["height"]
env = [[int(c) for c in row] for row in h["rows"]]
occ = {}
for e in d["lifetimes"]:
    if e["kind"] == "builder_bot":
        continue
    if e["born"] <= R and (e["died"] is None or e["died"] > R):
        if e["kind"] == "core":
            for dx in (0, 1):
                for dy in (0, 1):
                    occ[(e["x"] + dx, e["y"] + dy)] = "core"
        else:
            occ[(e["x"], e["y"])] = e["kind"]
WALK = ("conveyor", "splitter", None)


def walk(p):
    x, y = p
    return 0 <= x < W and 0 <= y < H and env[y][x] in (0, 2, 4) and occ.get(p) in WALK


dist = {(x0, y0): 0}
q = deque([(x0, y0)])
while q:
    p = q.popleft()
    for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        n = (p[0] + dx, p[1] + dy)
        if n not in dist and walk(n):
            dist[n] = dist[p] + 1
            q.append(n)
out = []
for y in range(H):
    for x in range(W):
        if env[y][x] in (2, 4) and (x, y) not in occ:
            best = min((dist[(x + dx, y + dy)], (x + dx, y + dy)) for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0))
                       if (x + dx, y + dy) in dist) if any((x + dx, y + dy) in dist for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0))) else (None, None)
            out.append((best[0] if best[0] is not None else 999, (x, y), "Ti" if env[y][x] == 2 else "V", best[1],
                        sorted(occ.get((x + dx, y + dy)) or "-" for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)))))
out.sort()
print("free ore at r%d: %d (Ti %d, V %d)" % (R, len(out), sum(1 for o in out if o[2] == "Ti"), sum(1 for o in out if o[2] == "V")))
for o in out[:N]:
    print("  dist %s ore %s %s stand %s neighbours %s" % o)
