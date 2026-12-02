"""blds.py DECODED.json R0 R1 [x0 y0 x1 y1] : the map and non-conveyor buildings born R0..R1 (both teams), with life."""
import json
import sys

d = json.load(open(sys.argv[1]))
R0, R1 = int(sys.argv[2]), int(sys.argv[3])
box = list(map(int, sys.argv[4:8])) if len(sys.argv) > 7 else None
if "--map" in sys.argv:
    for y, row in enumerate(d["header"]["rows"]):
        print("%2d " % y + "".join({"1": "#", "2": "o", "4": "v"}.get(str(t), ".") for t in row))
L = [l for l in d["lifetimes"] if R0 <= l["born"] <= R1 and l["kind"] not in ("conveyor", "core")]
for l in sorted(L, key=lambda l: l["born"]):
    if box and not (box[0] <= l["x"] <= box[2] and box[1] <= l["y"] <= box[3]):
        continue
    extra = ""
    if l["kind"] == "builder_bot":
        p = l.get("path", [])
        extra = "path " + " ".join("%d:(%d,%d)" % tuple(q) for q in p[:: max(1, len(p) // 25)])
    print(l["team"], l["kind"], (l["x"], l["y"]), "r%s-%s" % (l["born"], l["died"]), "hpmin", l.get("hp_min"), extra)
