"""Core spike rush per map: an attacker's spikes placed within Chebyshev 6 of the defender's core before r150 (>= 2 =
rushed). Per defender team and map: games rushed, first spike round (median), defender's titanium collected by r300
(median) when rushed and when not, and the defender's mines laid before the first enemy spike (median).
Question (2026-12-03): the server losses of v16 start with this rush (first stall a few rounds after the first core
spike on sognefjord, dovre, hallands, tjorn, fano, lofoten); how do the top teams hold it?
  python3 rush_hold.py --ours 'GLOB' DIR"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402
from cut_recovery import games  # noqa: E402


def med(v):
    v = sorted(v)
    return v[len(v) // 2] if v else -1


def main():
    rows = collections.defaultdict(lambda: {"rush": [], "calm": [], "first": [], "mines": []})
    for p, na, nb, mp in games(sys.argv[1:]):
        g = Game(p)
        R = g.d["rounds"]
        cores = {c["team"]: tuple(c["pos"]) for c in g.d["header"]["cores"]}
        name = {"A": na, "B": nb}
        pl = [e for e in g.d["events"] if e[1] == "place"]
        for dfn in "AB":
            att = "B" if dfn == "A" else "A"
            cx, cy = cores[dfn]
            sp = [e[0] for e in pl if e[4] == "spike" and e[3] == att and e[0] < 150
                  and max(abs(e[5] - cx), abs(e[6] - cy)) <= 6]
            col = R[min(300, len(R) - 1)][dfn]["titanium_collected"]
            k = (name[dfn], mp)
            if len(sp) >= 2:
                f = min(sp)
                rows[k]["rush"].append(col)
                rows[k]["first"].append(f)
                rows[k]["mines"].append(sum(1 for e in pl if e[4] == "mine" and e[3] == dfn and e[0] < f))
            else:
                rows[k]["calm"].append(col)
    print("defender         map          rushed/all  first  ti300_rushed  ti300_calm  mines_before_first")
    for (t, mp), d in sorted(rows.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        n = len(d["rush"]) + len(d["calm"])
        if not d["rush"]:
            continue
        print("%-16s %-12s %4d/%-4d %6d %12d %11d %10d" % (t[:16], mp, len(d["rush"]), n, med(d["first"]), med(d["rush"]),
                                                       med(d["calm"]), med(d["mines"])))


if __name__ == "__main__":
    main()
