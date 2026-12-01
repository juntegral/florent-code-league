"""v89: from the puppet scripts (server games), each enemy builder's path into our half of dovre seat B (x + y > 29): the
tiles it walked / landed on there up to its first spike build on our half, and that spike. Also how many builders of each
script passed each tile of our half by round R1 (where a mine would meet them).
  python3 -I walk89.py [R1=150] CELL ..."""
import collections
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
R1 = int(sys.argv[1])
half = lambda x, y: x + y > 29
tot = collections.Counter()
for c in sys.argv[2:]:
    sc = json.loads(gzip.open(os.path.join(HERE, "puppets", c + "_dovre_B.json.gz")).read())
    print("==", c)
    cell = collections.Counter()
    for k, b in enumerate(sc["bots"]):
        path = []
        pos = tuple(b["born"][1:])
        if half(*pos):
            path.append((b["born"][0], pos))
        hit = None
        for st in b["steps"]:
            r = st[0]
            if r > R1:
                break
            if st[1] in ("move", "throw", "land"):
                pos = (st[2], st[3])
                if half(*pos) and (not path or path[-1][1] != pos):
                    path.append((r, pos))
            if st[1] == "build" and st[2] == "spike" and half(st[3], st[4]) and hit is None:
                hit = (r, st[3], st[4], pos)
        seen = {p for _, p in path}
        for p in seen:
            cell[p] += 1
        if path:
            print("  bot%d born r%d %s: enter r%d %s, %d tiles; first spike %s; path %s" % (
                k, b["born"][0], tuple(b["born"][1:]), path[0][0], path[0][1], len(seen), hit,
                " ".join("%d,%d@%d" % (p[0], p[1], r) for r, p in path[:14])))
    for p, n in cell.items():
        tot[p] += 1
print("tiles of our half crossed by enemy builders by r%d (cells): %s" % (
    R1, " ".join("%d,%d:%d" % (p[0], p[1], n) for p, n in tot.most_common(30))))
