#!/usr/bin/env python3
"""v131: the weighted single-cost view (docs/build-v131-movegraph-2026-12-02.md 2.3).

weight(walk edge) = 1, weight(hop edge) = 2 + price / lam (price = floor(20 x scale) Ti, lam = Ti a round is worth).
1. Exactness: a full Dijkstra on that weighted graph (any number of hops, written here independently of
   tools/movegraph.py) against (a) mgraph.reach_w (the stored weighted planes) and (b) the K-bounded formula min over
   k <= K of R_k + k x price / lam, for every tile, both core sources, every map, every lam of mgraph.LAM: prints the
   tiles where they differ ((b) differs where the cheapest route needs more than K hops).
2. Figure: for MAP (default samso) and source c0, per tile the walk-only rounds, the Pareto front and the weighted choice
   at each lam; prints a summary table (how many tiles the weighted choice hops at all, the mean rounds and Ti) and a
   row-sample grid.
Usage: python3 -I weighted.py [MAP] [--scale S]"""
import heapq
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
import movegraph as M  # noqa: E402
import mgraph  # noqa: E402


def dijkstra(g, hop, src, w_hop):
    INF = float("inf")
    d = [INF] * (g.W * g.H)
    pq = []
    for t in src:
        d[t] = 0.0
        pq.append((0.0, t))
    heapq.heapify(pq)
    while pq:
        du, u = heapq.heappop(pq)
        if du > d[u]:
            continue
        for v in g.nbrs4(u):
            if du + 1 < d[v] - 1e-9:
                d[v] = du + 1
                heapq.heappush(pq, (d[v], v))
        for v in hop[u]:
            if du + w_hop < d[v] - 1e-9:
                d[v] = du + w_hop
                heapq.heappush(pq, (d[v], v))
    return d


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    scale = float(sys.argv[sys.argv.index("--scale") + 1]) if "--scale" in sys.argv else mgraph.OPEN_SCALE
    if "--scale" in sys.argv:
        args = [a for a in args if a != str(sys.argv[sys.argv.index("--scale") + 1])]
    fig = args[0] if args else "samso"
    p = mgraph.price(scale)
    names = sorted(mgraph._I.MAPS)
    print("price %d Ti (scale %.2f); lam %s" % (p, scale, mgraph.LAM))
    bad_all = badk_all = 0
    for name in names:
        g = M.Grid(name)
        hop = g.hops()
        line = []
        for s in ("c0", "c1"):
            src = [y * g.W + x for x, y in mgraph.source_tiles(name, s)]
            for ln, lam in sorted(mgraph.LAM.items()):
                d = dijkstra(g, hop, src, 2 + p / lam)
                bad = badk = 0
                for v in range(g.W * g.H):
                    if not g.ok[v]:
                        continue
                    t = (v % g.W, v // g.W)
                    rw = mgraph.reach_w(name, s, t, lam, scale)
                    if not (rw is None and d[v] == float("inf")) and (rw is None or abs(rw[0] - d[v]) > 1e-6):
                        bad += 1
                    kb = [mgraph.reach(name, s, t, k) for k in range(mgraph.K + 1)]
                    kb = [r + k * p / lam for k, r in enumerate(kb) if r is not None]
                    if (min(kb) if kb else float("inf")) - d[v] > 1e-6:
                        badk += 1
                bad_all += bad
                badk_all += badk
                line.append("%s/%s %d/%d" % (s, ln, bad, badk))
        print("%-11s tiles != full Dijkstra (stored plane / K-bounded formula): %s" % (name, ", ".join(line)))
    print("TOTAL mismatches: stored planes %d, K-bounded formula %d" % (bad_all, badk_all))

    name = fig
    g = M.Grid(name)
    W, H = g.W, g.H
    print("\n== %s, source c0 (core %s), price %d Ti" % (name, g.cores[0], p))
    tiles = [v for v in range(W * H) if g.ok[v] and mgraph.reach(name, "c0", (v % W, v // W), 0) is not None]
    rows = []
    for ln, lam in [("walk", None)] + sorted(mgraph.LAM.items(), key=lambda x: x[1]) + [("K-hop", 0.0)]:
        n_hop = sr = sti = 0
        for v in tiles:
            t = (v % W, v // W)
            if lam is None:
                r, k = mgraph.reach(name, "c0", t, 0), 0
            elif lam == 0.0:
                r, k = mgraph.reach(name, "c0", t, mgraph.K), mgraph.hops_used(name, "c0", t, mgraph.K)
            else:
                _, r, k = mgraph.reach_w(name, "c0", t, lam, scale)
            n_hop += k > 0
            sr += r
            sti += k * p
        rows.append((ln, "-" if lam is None else ("inf" if lam == 0.0 else "%.1f" % lam), n_hop, sr / len(tiles),
                     sti / len(tiles)))
    print("| choice | lam (Ti/round) | tiles that hop | mean rounds | mean Ti |")
    print("|---|---|---|---|---|")
    for ln, lm, nh, mr, mt in rows:
        print("| %s | %s | %d / %d | %.1f | %.1f |" % (ln, lm, nh, len(tiles), mr, mt))
    # a sample of tiles across the board: the Pareto front and each lam's choice
    print("\n| tile | walk | Pareto front (rounds, Ti) | early | mid | late |")
    print("|---|---|---|---|---|---|")
    c1 = g.cores[1]
    picks = [(c1[0] - 1, c1[1]), (W // 2, H // 2), (W // 2 + 3, H // 2 - 3), (W - 4, 3), (3, H - 4)]
    for t in picks:
        v = t[1] * W + t[0]
        if not (0 <= t[0] < W and 0 <= t[1] < H) or not g.ok[v]:
            continue
        ch = []
        for ln in ("early", "mid", "late"):
            w = mgraph.reach_w(name, "c0", t, ln, scale)
            ch.append("%d r, %d hop" % (w[1], w[2]) if w else "-")
        print("| %s | %s | %s | %s |" % (t, mgraph.reach(name, "c0", t, 0), mgraph.pareto(name, "c0", t, scale),
                                         " | ".join(ch)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
