"""Enemy sentinels whose line reaches a defender's core (5 straight / 4 diagonal from a core tile, R-TUR-02): life,
how they end (killed / alive), the defender's pieces placed beside them (Chebyshev 1) while they stood, by kind, and
the round of the first one. Question (2026-12-03): every server game of v16 that ended by core kill (19, both ways)
was a sentinel kill with 2-4 sentinels; how do the top teams remove sentinels aimed at their core?
  python3 sentinel_answer.py --ours 'GLOB' DIR | --local DIR"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402
from cut_recovery import games  # noqa: E402


def hits(x, y, cx, cy):
    for ax in (cx, cx + 1):
        for ay in (cy, cy + 1):
            dx, dy = ax - x, ay - y
            if (dx == 0 or dy == 0) and max(abs(dx), abs(dy)) <= 5:
                return True
            if abs(dx) == abs(dy) and abs(dx) <= 4:
                return True
    return False


def main():
    agg = collections.defaultdict(lambda: collections.defaultdict(list))
    for p, na, nb, mp in games(sys.argv[1:]):
        g = Game(p)
        n = len(g.d["rounds"])
        cores = {c["team"]: tuple(c["pos"]) for c in g.d["header"]["cores"]}
        name = {"A": na, "B": nb}
        place, gone = {}, {}
        for e in g.d["events"]:
            if e[1] == "place":
                place[e[2]] = e
            elif e[1] == "remove":
                gone[e[2]] = e[0]
        pl = list(place.values())
        for e in pl:
            if e[4] != "sentinel":
                continue
            dfn = "B" if e[3] == "A" else "A"
            cx, cy = cores[dfn]
            if not hits(e[5], e[6], cx, cy):
                continue
            r0, r1 = e[0], gone.get(e[2], n)
            killed = r1 < n and g.removed_hp.get((r1, e[2]), 1) <= 0
            beside = [q for q in pl if q[3] == dfn and r0 <= q[0] < r1 and max(abs(q[5] - e[5]), abs(q[6] - e[6])) == 1]
            d = agg[name[dfn]]
            d["life"].append(r1 - r0)
            d["killed"].append(killed)
            d["first"].append(min([q[0] for q in beside], default=None))
            d["r0"].append(r0)
            for q in beside:
                d["k_" + q[4]].append(1)
            d["core_end"].append(r1 >= n - 1 and g.d["rounds"][n - 1][dfn].get("core_hp", 1) <= 0)

    def med(v):
        v = sorted(x for x in v if x is not None)
        return v[len(v) // 2] if v else -1
    print("defender           n  killed%  life_med  answered%  first_answer_after(med)  beside: spike/barrier/sentinel/conveyor/mine per sentinel")
    for t, d in sorted(agg.items(), key=lambda kv: -len(kv[1]["life"])):
        k = len(d["life"])
        ans = [f - r for f, r in zip(d["first"], d["r0"]) if f is not None]
        print("%-16s %4d %7.0f %9d %10.0f %12d %18s" % (t[:16], k, 100 * sum(d["killed"]) / k, med(d["life"]),
              100 * len(ans) / k, med(ans), " / ".join("%.2f" % (len(d["k_" + x]) / k) for x in ("spike", "barrier", "sentinel", "conveyor", "mine"))))


if __name__ == "__main__":
    main()
