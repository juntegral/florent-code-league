"""Where cuts land: for each own conveyor / splitter removed at hp <= 0, its Chebyshev distance to the own core
(from the 2x2 core's nearest tile) and whether, with income flowing in the 25 rounds before it, income stopped for 25+ rounds after it; per team, by distance band.
  python3 cut_where.py --study DIR --ours 'GLOB' DIR"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402
from cut_recovery import games  # noqa: E402

BANDS = ((1, 2), (3, 4), (5, 7), (8, 99))


def dcore(t, c):
    dx = 0 if c[0] <= t[0] <= c[0] + 1 else min(abs(t[0] - c[0]), abs(t[0] - c[0] - 1))
    dy = 0 if c[1] <= t[1] <= c[1] + 1 else min(abs(t[1] - c[1]), abs(t[1] - c[1] - 1))
    return max(dx, dy)


def main():
    agg = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
    ng = collections.Counter()
    for p, na, nb, mp in games(sys.argv[1:]):
        g = Game(p)
        core = {c["team"]: tuple(c["pos"]) for c in g.d["header"]["cores"]}
        n = len(g._snap)
        for side, name in (("A", na), ("B", nb)):
            ng[name] += 1
            col = [g.d["rounds"][r][side]["titanium_collected"] for r in range(len(g.d["rounds"]))]
            nr = len(col)
            for r in range(1, n):
                prev, cur = g._snap[r - 1], g._snap[r]
                for i, (hp, dr, x, y) in prev.items():
                    if i in cur:
                        continue
                    lf = g.life.get(i)
                    if not lf or lf["team"] != side or lf["kind"] not in ("conveyor", "splitter"):
                        continue
                    if g.removed_hp.get((r, i), 1) > 0:
                        continue
                    d = dcore((x, y), core[side])
                    b = next(k for k, (lo, hi) in enumerate(BANDS) if lo <= d <= hi)
                    if r < 25 or col[r] == col[r - 25]:
                        continue                      # income already stopped before this cut
                    a = agg[name][b]
                    a[0] += 1
                    if r + 25 < nr and col[r + 25] == col[r]:
                        a[1] += 1
    print("team             games | cuts per game by core distance 1-2 / 3-4 / 5-7 / 8+  (share that stopped income)")
    for name, d in sorted(agg.items(), key=lambda kv: -ng[kv[0]]):
        k = ng[name]
        print("%-16s %5d | " % (name[:16], k) + "  ".join("%5.1f (%3d%%)" % (d[b][0] / k, 100 * d[b][1] // max(1, d[b][0]))
                                                       for b in range(len(BANDS))))


if __name__ == "__main__":
    main()
