"""Static features of the 15 rotation maps (tools/mapgen/mapcodec.py decoder).  Usage: python3 -I mapfeat.py > mapfeat.txt
Also writes mapfeat.json.  Definitions (all from seat A's core; maps are symmetric so seat B is the same):
  dM / dC       Manhattan / Chebyshev between the two cores' 2x2 centres.
  walk          4-neighbour BFS steps from the tiles beside core A to the tiles beside core B (walls and void block;
                ore tiles pass).  None = no walk path (pit map: only a launcher throw crosses).
  Ti own / V own  ore tiles closer by walk to core A than to core B (ties split) - one side's share.
  Ti<=8,<=12,<=16  Ti ore tiles of A's side within that walk distance of core A (mapmem-style 4-neighbour).
  Ti1/Ti3/Ti6   walk distance from core A to its 1st / 3rd / 6th nearest Ti ore tile; V1 the nearest Voltium.
  cut           vertex-disjoint walk paths between the two cores (max flow, unit tile capacity) = the width of the
                narrowest crossing (chokepoint).  0 when no walk path.
  pit maps: the pit is inserted (engine width); width 2 = a launcher throw crosses, width >= 3 = nothing crosses on foot
                or by throw, only a sentinel shot across a width <= 4 pit's edge rows.
  cut_d         walk distance from core A of the cut tiles found (min-max), where the choke sits (near A, middle, near B).
Standard library only."""
import json
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common_mp import MAPS, ROOT  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "tools", "mapgen"))
import mapcodec as mc  # noqa: E402

N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def load(name):
    """engine grid: a pit is inserted as `width` void columns (rows) at `at` (docs/rules-audit.md S05, g5/g8)."""
    m = mc.read(os.path.join(ROOT, "maps", name + ".map26"))
    W, H = m["width"], m["height"]
    g = {(x, y): m["rows"][y][x] for y in range(H) for x in range(W)}
    pit = m["pit"]
    if pit and pit["width"]:
        at, w = pit["at"], pit["width"]
        if pit["axis"] == "x":
            g = {((x + w if x >= at else x), y): t for (x, y), t in g.items()}
            g.update({(x, y): mc.VOID for x in range(at, at + w) for y in range(H)})
            m["cores"] = [(c[0], c[1] + w if c[1] >= at else c[1], c[2]) for c in m["cores"]]
            W += w
        else:
            g = {(x, (y + w if y >= at else y)): t for (x, y), t in g.items()}
            g.update({(x, y): mc.VOID for y in range(at, at + w) for x in range(W)})
            m["cores"] = [(c[0], c[1], c[2] + w if c[2] >= at else c[2]) for c in m["cores"]]
            H += w
    return m, W, H, g


def core_set(c):
    return {(c[1] + dx, c[2] + dy) for dx in (0, 1) for dy in (0, 1)}


def bfs(g, src):
    d = {p: 0 for p in src}
    q = deque(src)
    while q:
        p = q.popleft()
        for dx, dy in N4:
            n = (p[0] + dx, p[1] + dy)
            if n in g and n not in d and g[n] not in (mc.WALL, mc.VOID):
                d[n] = d[p] + 1
                q.append(n)
    return d


def ring(g, cs):
    out = set()
    for (x, y) in cs:
        for dx, dy in N4:
            n = (x + dx, y + dy)
            if n in g and n not in cs and g[n] not in (mc.WALL, mc.VOID):
                out.add(n)
    return out


def maxflow_cut(g, srcs, snks, blocked):
    """unit vertex capacities; returns (flow, cut tiles on the source side boundary)."""
    INF = 10 ** 9
    # node ids: (p, 0) in, (p, 1) out
    cap = {}
    adj = {}

    def add(u, v, c):
        cap[(u, v)] = cap.get((u, v), 0) + c
        cap.setdefault((v, u), 0)
        adj.setdefault(u, set()).add(v)
        adj.setdefault(v, set()).add(u)
    S, T = "S", "T"
    for p, t in g.items():
        if t in (mc.WALL, mc.VOID) or p in blocked:
            continue
        add((p, 0), (p, 1), INF if (p in srcs or p in snks) else 1)
        for dx, dy in N4:
            n = (p[0] + dx, p[1] + dy)
            if n in g and g[n] not in (mc.WALL, mc.VOID) and n not in blocked:
                add((p, 1), (n, 0), INF)
    for p in srcs:
        add(S, (p, 0), INF)
    for p in snks:
        add((p, 1), T, INF)
    flow = 0
    while True:
        par = {S: None}
        q = deque([S])
        while q and T not in par:
            u = q.popleft()
            for v in adj.get(u, ()):
                if v not in par and cap[(u, v)] > 0:
                    par[v] = u
                    q.append(v)
        if T not in par:
            break
        v = T
        while par[v] is not None:
            u = par[v]
            cap[(u, v)] -= 1
            cap[(v, u)] += 1
            v = u
        flow += 1
        if flow > 60:
            break
    seen = set(par)
    cut = [p for (p, s) in [k for k in adj if isinstance(k, tuple) and len(k) == 2 and isinstance(k[0], tuple)] if s == 0
           and (p, 0) in seen and (p, 1) not in seen]
    return flow, cut


def feat(name):
    m, W, H, g = load(name)
    cA = [c for c in m["cores"] if c[0] == 1] or m["cores"][:1]
    cB = [c for c in m["cores"] if c is not cA[0]]
    a, b = cA[0], cB[0]
    A, B = core_set(a), core_set(b)
    ctrA = (a[1] + 0.5, a[2] + 0.5)
    ctrB = (b[1] + 0.5, b[2] + 0.5)
    dM = abs(ctrA[0] - ctrB[0]) + abs(ctrA[1] - ctrB[1])
    dC = max(abs(ctrA[0] - ctrB[0]), abs(ctrA[1] - ctrB[1]))
    blk = A | B
    g2 = {p: (mc.WALL if p in blk else t) for p, t in g.items()}
    rA, rB = ring(g2, A), ring(g2, B)
    dA, dB = bfs(g2, rA), bfs(g2, rB)
    walk = min((dA[p] for p in rB if p in dA), default=None)
    ti = [p for p, t in g.items() if t == mc.TI]
    vo = [p for p, t in g.items() if t == mc.VOLT]

    def own(p):
        da, db = dA.get(p), dB.get(p)
        if da is None and db is None:
            return 0.5
        if db is None:
            return 1.0
        if da is None:
            return 0.0
        return 1.0 if da < db else (0.5 if da == db else 0.0)
    ti_own = sum(own(p) for p in ti)
    v_own = sum(own(p) for p in vo)
    tid = sorted(dA[p] for p in ti if p in dA and own(p) >= 0.5)
    vd = sorted(dA[p] for p in vo if p in dA and own(p) >= 0.5)
    ti_any = sorted(dA[p] for p in ti if p in dA)

    def nth(lst, k):
        return lst[k - 1] if len(lst) >= k else None
    if walk is None:
        cut, cut_d = 0, None
    else:
        flow, ct = maxflow_cut(g2, rA, rB, set())
        cut = flow
        ds = sorted(dA[p] for p in ct if p in dA)
        cut_d = (ds[0], ds[-1]) if ds else None
    flat = list(g.values())
    return {"map": name, "W": W, "H": H, "sym": mc.SYMS[m["symmetry"]], "eco": bool(m["game_mode"]), "pit": m["pit"],
            "coreA": (a[1], a[2]), "coreB": (b[1], b[2]), "dM": dM, "dC": dC, "walk": walk,
            "walls": flat.count(mc.WALL), "void": flat.count(mc.VOID), "ti": len(ti), "volt": len(vo),
            "ti_own": ti_own, "v_own": v_own,
            "ti_le8": sum(1 for d in tid if d <= 8), "ti_le12": sum(1 for d in tid if d <= 12), "ti_le16": sum(1 for d in tid if d <= 16),
            "ti1": nth(tid, 1), "ti3": nth(tid, 3), "ti6": nth(tid, 6), "v1": nth(vd, 1), "v_le12": sum(1 for d in vd if d <= 12),
            "ti_reach": len(ti_any), "cut": cut, "cut_d": cut_d}


def main():
    rows = [feat(n) for n in MAPS]
    json.dump(rows, open(os.path.join(HERE, "mapfeat.json"), "w"), indent=0)
    hdr = ("map", "WxH", "sym", "eco/pit", "cores", "dM", "walk", "walls", "void", "Ti", "V", "Ti own", "V own",
           "Ti<=8", "<=12", "<=16", "Ti1", "Ti3", "Ti6", "V1", "V<=12", "cut", "cut_d")
    print("\t".join(hdr))
    for r in rows:
        pit = ("eco " if r["eco"] else "") + ("pit %s%s w%s" % (r["pit"]["axis"], r["pit"]["at"], r["pit"]["width"]) if r["pit"] else "-")
        print("\t".join(str(x) for x in (r["map"], "%dx%d" % (r["W"], r["H"]), r["sym"], pit, "%s %s" % (r["coreA"], r["coreB"]),
                                         r["dM"], r["walk"], r["walls"], r["void"], r["ti"], r["volt"], r["ti_own"], r["v_own"],
                                         r["ti_le8"], r["ti_le12"], r["ti_le16"], r["ti1"], r["ti3"], r["ti6"], r["v1"], r["v_le12"],
                                         r["cut"], r["cut_d"])))


if __name__ == "__main__":
    main()
