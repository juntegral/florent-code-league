"""Early economy layout: per team, at r25..r200, own harvesters alive, core inlets (core_inlets.inlets) and harvesters
per inlet; and the round each new inlet first appears against the harvester count then. Question: do the top teams
open inlets before their lines fill (harvesters per inlet <= 4 from the start), and how many before r100?
  python3 early_inlets.py --study DIR --ours 'GLOB' DIR"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402
from cut_recovery import games  # noqa: E402
from core_inlets import inlets  # noqa: E402

RS = (25, 50, 75, 100, 150, 200)


def main():
    agg = collections.defaultdict(lambda: collections.defaultdict(list))
    for p, na, nb, mp in games(sys.argv[1:]):
        g = Game(p)
        n = len(g._snap)
        core = {c["team"]: tuple(c["pos"]) for c in g.d["header"]["cores"]}
        for side, name in (("A", na), ("B", nb)):
            for r in RS:
                if r >= n:
                    continue
                h = sum(1 for i in g._snap[r] if g.life.get(i, {}).get("team") == side and g.life[i]["kind"] == "harvester")
                k = inlets(g, r, side, core[side])
                agg[name][r].append((h, k))
    print("team              " + "  ".join("r%-3d harv/inlets" % r for r in RS))
    for name, d in sorted(agg.items(), key=lambda kv: -len(kv[1][25])):
        cells = []
        for r in RS:
            v = d[r]
            if not v:
                cells.append("%-16s" % "-")
                continue
            h = sum(a for a, _ in v) / len(v)
            k = sum(b for _, b in v) / len(v)
            cells.append("%4.1f / %-4.1f (%2d) " % (h, k, len(v)))
        print("%-16s  " % name[:16] + " ".join(cells))


if __name__ == "__main__":
    main()
