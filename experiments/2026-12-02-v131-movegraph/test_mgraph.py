#!/usr/bin/env python3
"""v131: checks of bots/v15/mgraph.py (python3 -I test_mgraph.py; exit 1 on a failure).
1. hop1 against brute force (min(|f - t|_1, 2 + min over L in N4(f), T in the r^2 26 disc of L of |T - t|_1)) for all
   offsets |dx|, |dy| <= 45.
2. The stored tables against tools/movegraph.py recomputed (c0 / c1, every hop plane and the any-hops plane, 5 maps).
3. The server hop chains (validate.py) as fixed cases: TF from sognefjord core (32,11) lands (25,11) r2 ... (8,12) r8
   (reach c1 from its spawn tile = the round, with 1..4 hops), samso (21,19) b2 chain, tjorn (17,13) b2 one hop.
4. ctx / enemy_round / race_first with a stand-in ct (the 15 maps' core keys)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
import movegraph as M  # noqa: E402
import mgraph  # noqa: E402

fails = 0


def check(ok, what):
    global fails
    if not ok:
        fails += 1
        print("FAIL", what)


disc = [(x, y) for x in range(-5, 6) for y in range(-5, 6) if x * x + y * y <= 26]
for dx in range(-45, 46):
    for dy in range(-45, 46):
        best = abs(dx) + abs(dy)
        for ax, ay in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for x, y in disc:
                v = 2 + abs(ax + x - dx) + abs(ay + y - dy)
                best = min(best, v)
        got = mgraph.hop1((0, 0), (dx, dy))
        check(got == best, "hop1 %d,%d got %d want %d" % (dx, dy, got, best))
print("1. hop1 checked, fails so far", fails)

for name in ("fano", "sognefjord", "samso", "tjorn", "gotland"):
    g = M.Grid(name)
    hop = g.hops()
    for s in ("c0", "c1"):
        src = [y * g.W + x for x, y in mgraph.source_tiles(name, s)]
        ls = M.layers(g, hop, src)
        ls.append(M.unlimited(g, hop, src, ls))
        for k, d in enumerate(ls):
            for v in range(g.W * g.H):
                want = None if d[v] >= 10 ** 9 else min(d[v], 254)
                got = mgraph.reach(name, s, (v % g.W, v // g.W), k if k <= M.K else mgraph.ANY)
                if got != want:
                    check(False, "%s %s k%d tile %d got %s want %s" % (name, s, k, v, got, want))
                    break
print("2. tables checked, fails so far", fails)


def chain(name, core, born, birth, lands):
    """Each landing (round, x, y) after j hops: the per-birth-tile layers give exactly round - born."""
    g = M.Grid(name)
    ls = M.layers(g, g.hops(), [birth[1] * g.W + birth[0]])
    for j, (r, x, y) in enumerate(lands, 1):
        check(ls[j][y * g.W + x] == r - born, "%s chain hop %d (%d,%d) r%d: graph %d" % (name, j, x, y, r,
                                                                                        ls[j][y * g.W + x]))
        # the ring table is never later than the observed landing (a lower bound)
        src = mgraph.core_src(name, core)
        check(mgraph.reach(name, src, (x, y), j) <= r - born, "%s ring table later than observed" % name)


chain("sognefjord", (32, 11), 0, (31, 11), [(2, 25, 11), (4, 19, 11), (6, 14, 12), (8, 8, 12)])
chain("sognefjord", (2, 11), 0, (4, 11), [(2, 10, 11), (4, 16, 11), (6, 21, 12), (8, 27, 12)])
chain("samso", (21, 19), 2, (20, 19), [(4, 19, 15), (6, 15, 11), (8, 9, 10)])
chain("samso", (3, 5), 2, (5, 6), [(4, 6, 10), (6, 10, 14), (8, 16, 15)])
chain("tjorn", (17, 13), 2, (16, 13), [(4, 10, 12)])
chain("tjorn", (3, 13), 2, (5, 13), [(4, 11, 12)])
print("3. server chains checked, fails so far", fails)


class CT:
    def __init__(self, w, h):
        self.w, self.h = w, h

    def get_map_width(self):
        return self.w

    def get_map_height(self):
        return self.h


for name, info in sorted(mgraph._I.MAPS.items()):
    if name in ("gotland", "varanger"):       # the shared key needs visible tiles (mapid DIFF): not with a stand-in
        continue
    for i, core in enumerate(info[3]):
        mgraph._CTX[0] = None
        c = mgraph.ctx(CT(info[0], info[1]), core)
        check(c == (name, "c%d" % i, "c%d" % (1 - i)), "ctx %s %s -> %s" % (name, core, c))
mgraph._CTX[0] = None
ct = CT(36, 24)
e = mgraph.enemy_round(ct, (32, 11), (27, 12))
check(e == 8, "enemy_round seat B (core (32,11)): TF's landing (27,12) = r8, got %s" % e)
e = mgraph.enemy_round(ct, (2, 11), (8, 12))
check(e == 8, "enemy_round seat A (core (2,11)): TF's landing (8,12) = r8, got %s" % e)
check(mgraph.enemy_round(ct, (2, 11), (8, 12), hops=0) is None, "walking only: the pit stops the enemy")
ok, m = mgraph.race_first(ct, (2, 11), (8, 12), 6)
check(ok and m == 1, "race_first beside at r6, mine r7, landing r8: %s %s" % (ok, m))
ok, m = mgraph.race_first(ct, (2, 11), (8, 12), 7)
check((not ok) and m == 0, "race_first beside at r7: the same round as the landing, read as late: %s %s" % (ok, m))
print("4. bot helpers checked")
print("FAILS", fails)
sys.exit(1 if fails else 0)
