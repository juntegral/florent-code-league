"""free.py DECODED.json ROUND SEAT [CH] : empty tiles (no building alive, not wall / ore) within Chebyshev CH (default 3) of
SEAT's core block at ROUND, with their Chebyshev distance and whether they are an entrance tile."""
import json
import sys

d = json.load(open(sys.argv[1]))
R = int(sys.argv[2])
seat = sys.argv[3]
CH = int(sys.argv[4]) if len(sys.argv) > 4 else 3
rows = d["header"]["rows"]
W, H = d["header"]["width"], d["header"]["height"]
c = {x["team"]: tuple(x["pos"]) for x in d["header"]["cores"]}[seat]
occ = {}
for l in d["lifetimes"]:
    if l["kind"] == "builder_bot" or l["born"] > R or (l["died"] is not None and l["died"] <= R):
        continue
    occ[(l["x"], l["y"])] = l["team"] + ":" + l["kind"]
ent = {(c[0], c[1] - 1), (c[0] + 1, c[1] - 1), (c[0] + 2, c[1]), (c[0] + 2, c[1] + 1), (c[0], c[1] + 2), (c[0] + 1, c[1] + 2),
       (c[0] - 1, c[1]), (c[0] - 1, c[1] + 1)}
out = []
for y in range(H):
    for x in range(W):
        dx = max(c[0] - x, x - c[0] - 1, 0)
        dy = max(c[1] - y, y - c[1] - 1, 0)
        ch = max(dx, dy)
        if ch == 0 or ch > CH or str(rows[y][x]) in ("1", "2", "4"):
            continue
        out.append((ch, (x, y), occ.get((x, y), "-"), "E" if (x, y) in ent else ""))
for o in sorted(out):
    print(*o)
