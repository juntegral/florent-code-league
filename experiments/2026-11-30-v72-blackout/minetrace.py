"""Mines of TEAM in a local replay (placed / removed, mine events) and the other team's builders on listed tiles.
  python3 -I minetrace.py REPLAY TEAM [RMAX] ['x,y x,y ...']"""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT + "/tools/replay")
import decode
d = decode.decode(sys.argv[1], with_entities=True)
tm = sys.argv[2]
RM = int(sys.argv[3]) if len(sys.argv) > 3 else 400
T = {tuple(int(v) for v in t.split(",")) for t in sys.argv[4].split()} if len(sys.argv) > 4 else None
pl = [(e[0], e[5], e[6]) for e in d["events"] if e[1] == "place" and e[3] == tm and e[4] == "mine" and e[0] <= RM]
rm = [(e[0], e[5], e[6]) for e in d["events"] if e[1] == "remove" and e[3] == tm and e[4] == "mine" and e[0] <= RM]
mk = [(e[0], e[4], e[5]) for e in d["events"] if e[1] == "mine" and e[0] <= RM]
print("placed", " ".join("r%d(%d,%d)" % x for x in pl))
print("removed", " ".join("r%d(%d,%d)" % x for x in rm))
print("mine events", " ".join("r%d(%s,%s)" % x for x in mk))
dm = [(e[0], e[5], e[6], e[7]) for e in d["events"] if e[1] == "damage" and e[3] == tm and e[4] == "mine" and e[0] <= RM]
print("mine damage", " ".join("r%d(%d,%d)%d" % x for x in dm))
at = [(e[0], e[3], e[4], e[5], e[6], e[7]) for e in d["events"] if e[1] in ("attack", "build_action") and e[0] <= RM
      and (e[6], e[7]) in {(x, y) for _, x, y in pl}]
print("acts on mine tiles", " ".join("r%d %s (%d,%d)->(%d,%d)" % x for x in at[:30]))
if T:
    for lf in d["lifetimes"]:
        if lf["team"] == tm or lf["kind"] != "builder_bot":
            continue
        path = [[lf["born"], lf["x"], lf["y"]]] + lf.get("path", [])
        hit = [(r, x, y) for r, x, y in path if (x, y) in T and r <= RM]
        if hit:
            print("enemy builder %d born r%d died %s on listed tiles: %s" % (lf["id"], lf["born"], lf["died"],
                  " ".join("r%d(%d,%d)" % h for h in hit[:8])))
