"""acts.py DECODED.json SEAT R0 R1 [step] : per band of rounds, my builders' heal targets (tile -> count, core block as
'core'), attacks, builds (kind@tile), and each builder's Chebyshev distance to my core at the band's start."""
import collections
import json
import sys

d = json.load(open(sys.argv[1]))
seat = sys.argv[2]
R0, R1 = int(sys.argv[3]), int(sys.argv[4])
step = int(sys.argv[5]) if len(sys.argv) > 5 else 10
c = {x["team"]: tuple(x["pos"]) for x in d["header"]["cores"]}[seat]
core = {(c[0] + i, c[1] + j) for i in (0, 1) for j in (0, 1)}
kind = {}
for l in d["lifetimes"]:
    kind[l["id"]] = l["kind"]


def ch(x, y):
    return max(max(c[0] - x, x - c[0] - 1, 0), max(c[1] - y, y - c[1] - 1, 0))


bots = [l for l in d["lifetimes"] if l["team"] == seat and l["kind"] == "builder_bot"]
for b0 in range(R0, R1, step):
    heal = collections.Counter()
    att = collections.Counter()
    bld = collections.Counter()
    for e in d["events"]:
        if b0 <= e[0] < b0 + step and len(e) > 3 and e[3] == seat:
            if e[1] == "heal":
                t = (e[6], e[7]) if len(e) > 7 else None
                heal["core" if t in core else t] += 1
            elif e[1] == "attack":
                att[(e[6], e[7]) if len(e) > 7 else None] += 1
            elif e[1] == "place" and e[4] != "builder_bot":
                bld["%s@%d,%d" % (e[4], e[5], e[6])] += 1
    pos = []
    for l in bots:
        if l["born"] > b0 or (l["died"] is not None and l["died"] <= b0):
            continue
        p = (l["x"], l["y"])
        for q in l.get("path", []):
            if q[0] <= b0:
                p = (q[1], q[2])
        pos.append(ch(*p))
    print("r%d-%d ch=%s heal=%s att=%s build=%s" % (b0, b0 + step - 1, sorted(pos), dict(heal), dict(att), dict(bld)))
