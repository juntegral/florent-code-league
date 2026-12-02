#!/usr/bin/env python3
"""v140 threat sets (docs/build-v140-landing-zone-2026-12-02.md 1): for a landing cell, every tile an enemy builder
born at r0 on its core's spawn ring can stand on by the observed landing round + SLACK with 1-4 launcher hops
(bots/v15/mgraph.py, v131: 52 of 52 server landings exact), from which its first harmful build is possible:
a spike on an orthogonal neighbour s of the tile (builders build on orthogonal neighbours only; a spike may not touch
an enemy core: Chebyshev 1 of our core block excluded; s free of our buildings at that round) whose reach (8 tiles
around s) holds our harvesters / conveyors near the core in the base's opening at the landing round + 12.
harm = 3 x harvesters + conveyors in the spike's reach. Ranked by (rounds after the observed landing, hops, -harm).
'same' = the tile is within r^2 26 of the observed last launcher (the same chain, same Ti and round: a free shift).

  python3 -I threat140.py CELL REPLAY      CELL in sognefjordA / sognefjordB / tjornB / samsoA; REPLAY = a base game of
                                           that cell (our layout); prints the table and the figure
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402
import mgraph  # noqa: E402

# cell: map, our core (top-left), enemy core, observed (landing tile, round, last launcher) from the server games
# (v122 1: TF sognefjord 7/7; v123 0: Fable tjorn B 3/3; v121 1: TF samso A 12/12)
CELLS = {
    "sognefjordA": ("sognefjord", (2, 11), (32, 11), (8, 12), 8, (13, 12)),
    "sognefjordB": ("sognefjord", (32, 11), (2, 11), (27, 12), 8, (22, 12)),
    "tjornB": ("tjorn", (17, 13), (3, 13), (13, 15), 4, (8, 15)),
    "samsoA": ("samso", (3, 5), (21, 19), (9, 10), 8, (14, 11)),
}
SLACK = 2
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
N8 = tuple((a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a, b) != (0, 0))


def cheb_core(M, x, y):
    return max(max(M[0] - x, x - M[0] - 1, 0), max(M[1] - y, y - M[1] - 1, 0))


def main():
    cell, rep = sys.argv[1], sys.argv[2]
    name, M, E, L, rL, LL = CELLS[cell]
    d = D.decode(rep, with_entities=True)
    W, H = d["header"]["width"], d["header"]["height"]
    seat = [c["team"] for c in d["header"]["cores"] if tuple(c["pos"]) == M][0]
    rows = d["header"]["rows"]

    def standable(x, y):
        if not (0 <= x < W and 0 <= y < H):
            return False
        if cheb_core(M, x, y) == 0 or cheb_core(E, x, y) == 0:
            return False
        return int(rows[y][x]) in (0, 2, 3, 4)       # decode rows: 1 wall, 5 pit, 2 / 4 ore

    tR = rL + 12
    ours = {}
    for lf in d["lifetimes"]:
        if lf["team"] == seat and lf["kind"] not in ("builder_bot", "core") and lf["born"] <= tR and \
                (lf.get("died") is None or lf["died"] > tR):
            ours[(lf["x"], lf["y"])] = lf["kind"]
    occ_at = {}
    for lf in d["lifetimes"]:
        if lf["team"] == seat and lf["kind"] not in ("builder_bot", "core", "mine"):
            occ_at[(lf["x"], lf["y"])] = lf["born"]
    src = mgraph.core_src(name, E)
    rows_out = []
    for y in range(H):
        for x in range(W):
            if not standable(x, y) or cheb_core(M, x, y) > 8:
                continue
            rr = [(mgraph.reach(name, src, (x, y), k) or 999) for k in range(0, 5)]
            arr = min(rr)
            if arr > rL + SLACK or occ_at.get((x, y), 999) <= arr:
                continue
            k = rr.index(arr)
            best = (0, None)
            for a, b in N4:
                s = (x + a, y + b)
                if not standable(*s) or cheb_core(M, *s) <= 1:
                    continue
                if occ_at.get(s, 999) <= arr + 1:
                    continue
                h = 0
                for p, q in N8:
                    kd = ours.get((s[0] + p, s[1] + q))
                    if kd == "harvester":
                        h += 3
                    elif kd in ("conveyor", "splitter"):
                        h += 1
                if h > best[0]:
                    best = (h, s)
            if best[0] == 0:
                continue
            same = (x - LL[0]) ** 2 + (y - LL[1]) ** 2 <= 26
            rows_out.append({"t": (x, y), "arr": arr, "dr": arr - rL, "hops": k, "harm": best[0], "spike": best[1],
                             "same": same, "obs": (x, y) == L, "dist": abs(x - L[0]) + abs(y - L[1])})
    rows_out.sort(key=lambda r: (not r["same"], r["dr"], r["hops"], -r["harm"], r["dist"]))
    print("cell %s map %s our core %s seat %s; observed landing %s r%d from launcher %s; layout at r%d: %s" % (
        cell, name, M, seat, L, rL, LL, tR, sorted((k, v[0]) for k, v in ours.items())))
    print("| # | tile | arrives | dr | hops | same launcher | harm | spike tile | dist from observed |")
    print("|---|---|---|---|---|---|---|---|---|")
    for i, r in enumerate(rows_out):
        print("| %d | %s%s | r%d | %+d | %d | %s | %d | %s | %d |" % (
            i + 1, r["t"], " (obs)" if r["obs"] else "", r["arr"], r["dr"], r["hops"], "yes" if r["same"] else "-",
            r["harm"], r["spike"], r["dist"]))
    # figure: Chebyshev 8 box around our core
    T = {r["t"]: r for r in rows_out}
    xs = range(max(0, M[0] - 8), min(W, M[0] + 10))
    ys = range(max(0, M[1] - 8), min(H, M[1] + 10))
    print("\nfigure (x %d..%d, y %d..%d): C core, H harvester, c conveyor, b barrier, L launcher; threat tiles: "
          "digit = harm 1-9 (+ = 10+), uppercase-ish marks: '@' observed landing; '#' wall/pit, '.' free" % (
              xs[0], xs[-1], ys[0], ys[-1]))
    print("    " + "".join("%3d" % x for x in xs))
    for y in ys:
        line = []
        for x in xs:
            if cheb_core(M, x, y) == 0:
                ch = "C"
            elif (x, y) == L:
                ch = "@"
            elif (x, y) in T:
                h = T[(x, y)]["harm"]
                ch = str(h) if h < 10 else "+"
                if not T[(x, y)]["same"]:
                    ch = ch + "'"
            elif (x, y) in ours:
                ch = {"harvester": "H", "conveyor": "c", "barrier": "b", "launcher": "L", "mine": "m",
                      "spike": "s"}.get(ours[(x, y)], "?")
            elif not standable(x, y):
                ch = "#"
            else:
                ch = "."
            line.append("%3s" % ch)
        print("%3d " % y + "".join(line))
    json.dump(rows_out, open(os.path.join(HERE, "threat_%s.json" % cell), "w"), indent=0, default=list)


if __name__ == "__main__":
    main()
