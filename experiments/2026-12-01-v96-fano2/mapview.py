"""Map with buildings of TEAM (mines M, spikes S, harvesters H) laid by round R, and the enemy's (lower case).
  python3 -I mapview.py DEC.json TEAM R"""
import json, sys

d = json.load(open(sys.argv[1]))
team, R = sys.argv[2], int(sys.argv[3])
h = d["header"]
rows = h["rows"]
print("size", h["width"], h["height"], "cores", h["cores"], "winner", d["result"]["winner"], d["result"]["win_condition"],
      d["result"]["turns"])
g = [list(r) if isinstance(r, str) else list(map(str, r)) for r in rows]
sym = {"mine": "M", "spike": "S", "harvester": "H", "sentinel": "T", "launcher": "L", "gunner": "G", "barrier": "B"}
for e in d["lifetimes"]:
    k = sym.get(e["kind"])
    if not k or e["born"] > R or (e["died"] is not None and e["died"] < R):
        continue
    if e["team"] != team:
        k = k.lower()
    try:
        g[e["y"]][e["x"]] = k
    except IndexError:
        pass
print("    " + "".join("%d" % (x % 10) for x in range(h["width"])))
for y, r in enumerate(g):
    print("%3d %s" % (y, "".join(c[0] for c in r)))
mines = sorted((e["born"], e["died"], e["x"], e["y"]) for e in d["lifetimes"] if e["team"] == team and e["kind"] == "mine")
print("our mines (born, died, x, y):", mines[:40], "total", len(mines))
hv = sorted((e["born"], e["died"], e["x"], e["y"]) for e in d["lifetimes"] if e["team"] == team and e["kind"] == "harvester")
print("our harvesters:", hv)
for e in d["lifetimes"]:
    if e["team"] == team and e["kind"] == "builder_bot" and e["born"] <= 60:
        print("builder", e["id"], "born", e["born"], "died", e["died"], "path", [tuple(p) for p in (e.get("path") or [])][:40])
