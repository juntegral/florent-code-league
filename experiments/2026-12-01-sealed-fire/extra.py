"""Extra checks: (a) minimum ray length needed to hit any TF econ tile on the other side; (b) oresund: where every recorded
team's harvesters sit (ore kind, edge column x=12/17 = reachable by a cross-pit sentinel); (c) cost at early rounds."""
import glob, gzip, json, os, sys, collections
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "mapgen")); sys.path.insert(0, os.path.join(ROOT, "tools"))
import mapcodec as mc
from mapid_build import board
D8 = [(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]
for name in ("inari", "oresund", "varanger"):
    m = mc.read(os.path.join(ROOT, "maps", name + ".map26")); w, h, g, cores = board(m)
    ok = lambda x, y: g[y][x] not in (mc.WALL, mc.VOID)
    cs = sorted(cores)
    def comp(s):
        seen = {s}; q = [s]
        while q:
            x, y = q.pop()
            for dx, dy in D8[:4]:
                n = (x+dx, y+dy)
                if 0 <= n[0] < w and 0 <= n[1] < h and n not in seen and ok(*n): seen.add(n); q.append(n)
        return seen
    s0, s1 = comp(cs[0][1:]), comp(cs[1][1:])
    best = {"card": 99, "diag": 99}; arg = {}
    for (x, y) in s0:
        for dx, dy in D8:
            for k in range(1, 20):
                t = (x+dx*k, y+dy*k)
                if t in s1:
                    key = "card" if dx == 0 or dy == 0 else "diag"
                    if k < best[key]: best[key] = k; arg[key] = ((x, y), (dx, dy), t)
                    break
    print(name, "min ray length to ANY tile of the other island: cardinal", best["card"], arg.get("card"), " diagonal", best["diag"], arg.get("diag"), "(sentinel limit 5/4, gunner 3/2)")
    for f in sorted(glob.glob(os.path.join(ROOT, "experiments/*/puppets/*_%s_*.json.gz" % name))):
        p = json.load(gzip.open(f)); own = tuple(p["own"])
        mine = s0 if own == cs[0][1:] else s1
        hv = collections.Counter(); edge = []
        for b in p["bots"]:
            for st in b["steps"]:
                if st[1] == "build" and st[2] == "harvester":
                    t = (st[3], st[4]); hv[{mc.TI: "Ti", mc.VOLT: "V"}.get(g[t[1]][t[0]], "?")] += 1
                    if name == "oresund" and t[0] in (12, 17): edge.append((t, st[0]))
        print("  ", os.path.relpath(f, ROOT).split("/")[-1], "team", p["team"], "ver", p.get("version"), "harv builds", dict(hv), "edge-col harvesters", edge)
