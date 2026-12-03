"""Mines per team: how many laid by r30 / r60 / r100 / r1000 (mean per game), Chebyshev distance from the own core
(median), and enemy builders killed by them (an enemy builder_bot removed dead on a tile whose mine of ours went off
the same round). Question (2026-12-03, sognefjord: Merch spikes our core from r19; Fable and Merch at home lay mines on
the core ring and the lane from r8): do the top teams mine early everywhere, and do the mines kill?
  python3 mine_use.py --ours 'GLOB' DIR [--local DIR]"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402
from cut_recovery import games  # noqa: E402

RS = (30, 60, 100, 1000)


def main():
    agg = collections.defaultdict(lambda: collections.defaultdict(list))
    dist = collections.defaultdict(list)
    for p, na, nb, mp in games(sys.argv[1:]):
        g = Game(p)
        cores = {c["team"]: tuple(c["pos"]) for c in g.d["header"]["cores"]}
        name = {"A": na, "B": nb}
        mines = {}
        kills = collections.Counter()
        rem = collections.defaultdict(list)
        for e in g.d["events"]:
            if e[1] == "place" and e[4] == "mine":
                mines[e[2]] = e
            elif e[1] == "remove":
                rem[e[0]].append(e)
        for r, es in rem.items():
            gone_mines = {(e[5], e[6]): e[3] for e in es if e[4] == "mine"}
            for e in es:
                if e[4] == "builder_bot" and (e[5], e[6]) in gone_mines and gone_mines[(e[5], e[6])] != e[3]:
                    kills[gone_mines[(e[5], e[6])]] += 1
        for side in "AB":
            t = name[side]
            cx, cy = cores[side]
            own = [e for e in mines.values() if e[3] == side]
            for R in RS:
                agg[t][R].append(sum(1 for e in own if e[0] <= R))
            agg[t]["kill"].append(kills[side])
            dist[t] += [max(abs(e[5] - cx), abs(e[6] - cy)) for e in own if e[0] <= 100]
    print("team              games  mines<=r30  r60  r100  r1000  kills/game  median_cheb_core(<=r100)")
    for t, d in sorted(agg.items(), key=lambda kv: -len(kv[1][30])):
        n = len(d[30])
        dd = sorted(dist[t])
        print("%-16s %6d %10.1f %5.1f %5.1f %6.1f %10.2f %10s" % (t[:16], n, *[sum(d[R]) / n for R in RS],
                                                               sum(d["kill"]) / n, dd[len(dd) // 2] if dd else "-"))


if __name__ == "__main__":
    main()
