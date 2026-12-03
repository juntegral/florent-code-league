"""Per team on one map: at r50..r600, own harvesters, builders, spikes, conveyors alive and titanium collected so far.
Question (sognefjord, 2026-12-03): what do top teams build on this map that we do not (our builders go to DEF.pick)?
  python3 map_timeline.py MAP --ours 'GLOB' DIR [--local DIR]"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402
from cut_recovery import games  # noqa: E402

RS = (50, 100, 200, 300, 400, 600)
KINDS = ("harvester", "builder_bot", "spike", "conveyor")


def main():
    mp = sys.argv[1]
    agg = collections.defaultdict(lambda: collections.defaultdict(list))
    for p, na, nb, m in games(sys.argv[2:]):
        if m != mp:
            continue
        g = Game(p)
        n = len(g._snap)
        for side, name in (("A", na), ("B", nb)):
            for r in RS:
                if r >= n:
                    continue
                c = collections.Counter(g.life[i]["kind"] for i in g._snap[r]
                                        if g.life.get(i, {}).get("team") == side)
                ti = g.d["rounds"][r][side]["titanium_collected"]
                agg[name][r].append([c[k] for k in KINDS] + [ti])
    print("map %s; cells: harv/build/spike/conv ti(k)" % mp)
    print("%-16s n  " % "team" + "".join("r%-21d" % r for r in RS))
    for name, d in sorted(agg.items(), key=lambda kv: -len(kv[1][50])):
        cells = []
        for r in RS:
            v = d[r]
            if not v:
                cells.append("%-22s" % "-")
                continue
            a = [sum(x[j] for x in v) / len(v) for j in range(5)]
            cells.append("%4.1f/%3.1f/%3.1f/%4.1f %5.1f " % (a[0], a[1], a[2], a[3], a[4] / 1000))
        print("%-16s %2d " % (name[:16], len(d[50])) + "".join(cells))


if __name__ == "__main__":
    main()
