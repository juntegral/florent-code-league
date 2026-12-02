"""grid.py DECODED.json ROUND x0 y0 x1 y1 : board snapshot. walls #, ore o (Ti) v (Vo); buildings upper=A lower=B:
C core, S sentinel, P spike, B barrier, H harvester, c conveyor/splitter, G gunner, L launcher, M mine;
builders '@' (A) '&' (B) drawn over buildings."""
import json
import sys

d = json.load(open(sys.argv[1]))
R = int(sys.argv[2])
x0, y0, x1, y1 = map(int, sys.argv[3:7])
rows = d["header"]["rows"]
K = {"core": "C", "sentinel": "S", "spike": "P", "barrier": "B", "harvester": "H", "conveyor": "=", "splitter": "%",
     "gunner": "G", "launcher": "L", "mine": "M", "armoured_conveyor": "=", "bridge": "^"}
g = {}
for y in range(y0, y1 + 1):
    for x in range(x0, x1 + 1):
        t = str(rows[y][x])
        g[(x, y)] = {"1": "#", "2": "o", "4": "v"}.get(t, ".")
units = []
for l in d["lifetimes"]:
    if l["born"] > R or (l["died"] is not None and l["died"] <= R):
        continue
    if l["kind"] == "builder_bot":
        pos = (l["x"], l["y"])
        for p in l.get("path", []):
            if p[0] <= R:
                pos = (p[1], p[2])
        units.append((pos, l["team"]))
        continue
    k = K.get(l["kind"], "?")
    k = (k.upper() if l["team"] == "A" else k.lower()) if k.isalpha() else (k if l["team"] == "A" else {"=": "-", "%": "~", "^": "v"}[k])
    if l["kind"] == "core":
        for dx in (0, 1):
            for dy in (0, 1):
                g[(l["x"] + dx, l["y"] + dy)] = k
    if (l["x"], l["y"]) in g:
        g[(l["x"], l["y"])] = k
for pos, t in units:
    if pos in g:
        g[pos] = "@" if t == "A" else "&"
print("   " + "".join(str(x % 10) for x in range(x0, x1 + 1)))
for y in range(y0, y1 + 1):
    print("%2d %s" % (y, "".join(g[(x, y)] for x in range(x0, x1 + 1))))
rr = d["rounds"][min(R, len(d["rounds"]) - 1)]
print("A", {k: rr["A"].get(k) for k in ("titanium", "titanium_collected", "core_hp", "builder_bots", "ammo")},
      "B", {k: rr["B"].get(k) for k in ("titanium", "ammo", "builder_bots", "core_hp")})
