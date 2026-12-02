#!/usr/bin/env python3
"""v131: the opening threat table from the movement graph (docs/build-v131-movegraph-2026-12-02.md 5).
Per map and seat (our core), for an enemy builder born r0 beside its core: the earliest round it can stand within
Chebyshev 6 of our core block (TF's landing distance on sognefjord / samso) and on our spawn ring, walking only / with
at most 1, 2, 4 hops / any hops; '-' = never. Usage: python3 -I threat.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
import mgraph  # noqa: E402

BUD = (0, 1, 2, 4, mgraph.ANY)


def cheb_block(c, t):
    dx = 0 if c[0] <= t[0] <= c[0] + 1 else min(abs(t[0] - c[0]), abs(t[0] - c[0] - 1))
    dy = 0 if c[1] <= t[1] <= c[1] + 1 else min(abs(t[1] - c[1]), abs(t[1] - c[1] - 1))
    return max(dx, dy)


def main():
    print("| map | our core | enemy at Chebyshev <= 6 of our core: walk / 1 / 2 / 4 / any hops | enemy on our spawn ring: "
          "walk / 1 / 2 / 4 / any |")
    print("|---|---|---|---|")
    for name, info in sorted(mgraph._I.MAPS.items()):
        W, H = info[0], info[1]
        for i, core in enumerate(info[3]):
            ours, en = "c%d" % i, "c%d" % (1 - i)
            near = [(x, y) for y in range(H) for x in range(W) if cheb_block(core, (x, y)) <= 6]
            ring = mgraph.source_tiles(name, ours)
            cols = []
            for tiles in (near, ring):
                vals = []
                for k in BUD:
                    rs = [mgraph.reach(name, en, t, k) for t in tiles]
                    rs = [r for r in rs if r is not None]
                    vals.append(str(min(rs)) if rs else "-")
                cols.append(" / ".join(vals))
            print("| %s | %s | %s | %s |" % (name, core, cols[0], cols[1]))


if __name__ == "__main__":
    main()
