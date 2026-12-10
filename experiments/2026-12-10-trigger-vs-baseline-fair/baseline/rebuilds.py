"""Own buildings killed by enemy fire and rebuilt on the same tile: python3 -I out/rebuilds.py out/dec/X.json TEAM
Counts per (tile, kind): placements, how many ended with hp <= 0 (killed), and which enemy shooter kinds hit it.
Titanium spent is estimated from the stock drop is not attempted (cost depends on scale) -> placements only."""
import json, sys, collections
d = json.load(open(sys.argv[1])); t = sys.argv[2]
life = {e["id"]: e for e in d["lifetimes"]}
fire = collections.defaultdict(list)
for e in d["events"]:
    if e[1] == "fire" and e[2] != t:
        fire[(e[0], e[6], e[7])].append(e[3])
c = collections.defaultdict(lambda: [0, 0, collections.Counter(), []])
for e in d["lifetimes"]:
    if e["team"] != t or e["kind"] in ("builder_bot", "core"):
        continue
    k = (e["x"], e["y"], e["kind"])
    c[k][0] += 1
    c[k][3].append(e["born"])
    if e["died"] is not None and e["hp_last"] <= 0:
        c[k][1] += 1
        for r in range(e["born"], e["died"] + 1):
            for s in fire.get((r, e["x"], e["y"]), []):
                c[k][2][s] += 1
rows = sorted(c.items(), key=lambda kv: -kv[1][1])
for (x, y, k), (n, killed, by, born) in rows:
    if killed >= 3:
        print("(%2d,%2d) %-9s placed %3d killed %3d by %s  first %d last %d" % (x, y, k, n, killed, dict(by), born[0], born[-1]))
