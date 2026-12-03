"""Line flow at round RR (2026-12-04): Per team at round RR: core inlets in use, harvester load per line, the flow cap sum(min(load,4))*2.5/round,
and the measured titanium_collected rate over RR..RR+100. Only games that last past RR+100. Question: is our flow short of v75 on generated maps (inari 68 vs 80 came from a v75 map table)?
  python3 -I line_flow.py DIR N RR"""
import sys, glob, os, json, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../tools/replay"))
from render import Game
V = {"north": (0, -1), "northeast": (1, -1), "east": (1, 0), "southeast": (1, 1), "south": (0, 1),
     "southwest": (-1, 1), "west": (-1, 0), "northwest": (-1, -1)}
RR = int(sys.argv[3])
def med(v):
    v = sorted(v); return v[len(v)//2] if v else -1
agg = collections.defaultdict(list)
for p in sorted(glob.glob(os.path.join(sys.argv[1], "*.r26")))[:int(sys.argv[2])]:
    j = json.load(open(p[:-4] + ".json"))
    if j["turns"] < RR + 101:
        continue
    us = "A" if "_A_" in os.path.basename(p) else "B"
    g = Game(p); Rd = g.d["rounds"]
    ents = g.entities(RR)
    for who, t in (("us", us), ("v75", "B" if us == "A" else "A")):
        core = next(tuple(k["pos"]) for k in g.d["header"]["cores"] if k["team"] == t)
        ctiles = {(core[0] + i, core[1] + j) for i in (0, 1) for j in (0, 1)}
        conv = {(e["x"], e["y"]): e["dir"] for e in ents if e["team"] == t and e["kind"] == "conveyor"}
        harv = [(e["x"], e["y"]) for e in ents if e["team"] == t and e["kind"] == "harvester"]
        inlet = {}
        for c in conv:
            trail, cur, res = [], c, None
            for _ in range(300):
                if cur in inlet:
                    res = inlet[cur]; break
                if cur not in conv or conv[cur] not in V:
                    break
                trail.append(cur)
                dx, dy = V[conv[cur]]
                nx = (cur[0] + dx, cur[1] + dy)
                if nx in ctiles:
                    res = cur; break
                cur = nx
            for u in trail:
                inlet[u] = res
        load = collections.Counter()
        direct = 0
        for h in harv:
            seen = set()
            for d in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                v = (h[0] + d[0], h[1] + d[1])
                if v in ctiles:
                    direct += 1
                i = inlet.get(v)
                if i is not None and i not in seen:
                    seen.add(i); load[i] += 1
        cap = sum(min(x, 4) for x in load.values()) * 2.5
        rate = (Rd[RR + 100][t]["titanium_collected"] - Rd[RR][t]["titanium_collected"]) / 100
        agg[who].append((len(load), cap, rate, sum(load.values()), sum(1 for x in load.values() if x < 4),
                         sum(max(0, x - 4) for x in load.values()), len(harv)))
for who, v in agg.items():
    n = len(v)
    print(who, "games", n, "inlets med", med([a[0] for a in v]), "cap med", med([a[1] for a in v]), "rate med", med([a[2] for a in v]),
          "lines<4 med", med([a[4] for a in v]), "excess harv med", med([a[5] for a in v]), "harv med", med([a[6] for a in v]),
          "rate/cap med", round(med([a[2] / a[1] for a in v if a[1]]), 2))
if len(agg) == 2:
    pairs = list(zip(agg["us"], agg["v75"]))
    print("rate us>v75", sum(1 for a, b in pairs if a[2] > b[2]), "of", len(pairs), "; inlets us<v75", sum(1 for a, b in pairs if a[0] < b[0]),
          "; cap us<v75", sum(1 for a, b in pairs if a[1] < b[1]))
