"""Cost scale (docs/florent-docs.md 1334: conveyor/splitter/barrier/mine +1%, harvester +5%, launcher/spike +10%,
builder/gunner/sentinel +20%) and stock per team at r50/100/200/400, from the replay's per-round 'kinds' counts, with
the share of the scale from builders and conveyors. Question (2026-12-03): v16 picks an enemy spike and cannot pay the
side spike (131 of 199 picked-only); is our spike dearer than the top teams' (scale) or our stock lower?
  python3 scale_cmp.py --ours 'GLOB' DIR | --local DIR"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402
from cut_recovery import games  # noqa: E402

W = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10,
     "builder_bot": 20, "gunner": 20, "sentinel": 20}
RS = (50, 100, 200, 400)


def main():
    agg = collections.defaultdict(lambda: collections.defaultdict(list))
    for p, na, nb, mp in games(sys.argv[1:]):
        g = Game(p)
        R = g.d["rounds"]
        for side, t in (("A", na), ("B", nb)):
            for r in RS:
                if r >= len(R):
                    continue
                k = R[r][side].get("kinds", {})
                sc = 100 + sum(W.get(a, 0) * v for a, v in k.items())
                agg[t][r].append((sc, R[r][side].get("titanium", 0), 20 * k.get("builder_bot", 0),
                                  k.get("conveyor", 0) + k.get("splitter", 0)))

    def med(v):
        v = sorted(v)
        return v[len(v) // 2]
    print("team              " + "".join("r%-4d scale stock bld%% conv   " % r for r in RS))
    for t, d in sorted(agg.items(), key=lambda kv: -len(kv[1][50])):
        cells = []
        for r in RS:
            v = d[r]
            if not v:
                cells.append(" " * 30)
                continue
            cells.append("     %5d %5d %4d %4d   " % (med([a[0] for a in v]), med([a[1] for a in v]), med([a[2] for a in v]),
                                                     med([a[3] for a in v])))
        print("%-16s " % t[:16] + "".join(cells))


if __name__ == "__main__":
    main()
