"""Enemy spikes placed within Chebyshev 3 of our core before r400 and how long they stood (2026-12-04). Server v119
vs Clankers: spikes 2 tiles from our core stood 600-900 rounds; local out_nw (v16 @ 16cfaed, 186 games): 241 such
spikes, 41 stood 100+ rounds (lofoten A CUTT (4,1): 290 rounds while our builder flipped targets every round).
  python3 -I home_spike_life.py DIR [DIR...]   (local run_set output: <map>_<A|B>_<opp>_<seed>.r26)"""
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402


def main():
    for d in sys.argv[1:]:
        life = []
        for p in sorted(glob.glob(os.path.join(d, "*.r26"))):
            b = os.path.basename(p)
            us = "A" if "_A_" in b else "B"
            th = "B" if us == "A" else "A"
            g = Game(p)
            n = len(g.d["rounds"])
            cx, cy = next(tuple(k["pos"]) for k in g.d["header"]["cores"] if k["team"] == us)
            gone = {e[2]: e[0] for e in g.d["events"] if e[1] == "remove"}
            for e in g.d["events"]:
                if e[1] == "place" and e[3] == th and e[4] == "spike" and e[0] < 400:
                    x, y = e[5], e[6]
                    if max(max(cx - x, 0, x - cx - 1), max(cy - y, 0, y - cy - 1)) <= 3:
                        life.append(gone.get(e[2], n) - e[0])
        life.sort()
        print("%s  spikes %d  life>=100 %d  life>=50 %d  median %d" % (
            os.path.basename(d.rstrip("/")), len(life), sum(1 for x in life if x >= 100),
            sum(1 for x in life if x >= 50), life[len(life) // 2] if life else -1))


if __name__ == "__main__":
    main()
