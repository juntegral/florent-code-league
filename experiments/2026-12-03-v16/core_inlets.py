"""How many separate inlets feed each team's core: own conveyors / splitters on a tile next to a core tile (4 sides)
whose direction points into the core, at fixed rounds. One cut stops 58% of our income-carrying cuts (v112) against
10-21% for Merch / Cookie / Clankers (cut_recovery.py); a single trunk would explain it.
  python3 core_inlets.py --study DIR --ours 'GLOB' DIR"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402
from cut_recovery import games  # noqa: E402

STEP = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}
RS = (100, 200, 400, 700)


def inlets(g, r, side, core):
    ct = {(core[0] + a, core[1] + b) for a in (0, 1) for b in (0, 1)}
    n = 0
    for i, (hp, dr, x, y) in g._snap[r].items():
        lf = g.life.get(i)
        if not lf or lf["team"] != side or lf["kind"] not in ("conveyor", "splitter"):
            continue
        if lf["kind"] == "splitter":
            if any((x + dx, y + dy) in ct for dx, dy in STEP.values()):
                n += 1
            continue
        s = STEP.get(dr)
        if s and (x + s[0], y + s[1]) in ct:
            n += 1
    return n


def main():
    agg = collections.defaultdict(lambda: collections.defaultdict(list))
    for p, na, nb, mp in games(sys.argv[1:]):
        g = Game(p)
        core = {c["team"]: tuple(c["pos"]) for c in g.d["header"]["cores"]}
        n = len(g._snap)
        for side, name in (("A", na), ("B", nb)):
            for r in RS:
                if r < n:
                    agg[name][r].append(inlets(g, r, side, core[side]))
    print("%-16s " % "team" + " ".join("r%-3d mean (n)  " % r for r in RS))
    for name, d in sorted(agg.items(), key=lambda kv: -len(kv[1][100])):
        print("%-16s " % name[:16] + " ".join("%4.1f (%3d)     " % (sum(d[r]) / len(d[r]), len(d[r])) if d[r] else "   -           "
                                             for r in RS))


if __name__ == "__main__":
    main()
