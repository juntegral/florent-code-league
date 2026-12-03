"""Enemy spikes placed near a team's core (Chebyshev <= 4 from a core tile): how long they live, how they end (killed
by damage / removed by owner / alive at end), and what the defender did: own spikes placed beside it (Chebyshev 1)
before it died, builder hits on it (fire events by builder_bot at its tile), and the defender's income while it stood.
Question (2026-12-03, sognefjord vs v75: two enemy spikes at our core entrance from r25, income 0 for the rest of
the game): do the top teams meet this, and how do they clear it?
  python3 core_spike.py --ours 'GLOB' DIR [--local DIR]"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402
from cut_recovery import games  # noqa: E402


def main():
    agg = collections.defaultdict(lambda: collections.Counter())
    life = collections.defaultdict(list)
    react = collections.defaultdict(list)
    stock = collections.defaultdict(list)
    nostock = collections.defaultdict(list)
    for p, na, nb, mp in games(sys.argv[1:]):
        g = Game(p)
        n = len(g._snap)
        cores = {c["team"]: tuple(c["pos"]) for c in g.d["header"]["cores"]}
        name = {"A": na, "B": nb}
        place = {}
        gone = {}
        for e in g.d["events"]:
            if e[1] == "place":
                place[e[2]] = e
            elif e[1] == "remove":
                gone[e[2]] = e
        fires = collections.defaultdict(list)
        for e in g.d["events"]:
            if e[1] == "fire":
                fires[(e[6], e[7])].append(e)
        for sid, e in place.items():
            if e[4] != "spike":
                continue
            att = e[3]
            dfn = "B" if att == "A" else "A"
            cx, cy = cores[dfn]
            x, y = e[5], e[6]
            if max(abs(x - cx), abs(y - cy)) > 5:      # core is 3x3 around pos: Chebyshev <= 4 from a core tile
                continue
            r0 = e[0]
            ge = gone.get(sid)
            r1 = ge[0] if ge else n
            how = "alive" if ge is None else ("killed" if g.removed_hp.get((r1, sid), 1) <= 0 else "removed")
            mine = [q for q in place.values() if q[4] == "spike" and q[3] == dfn and max(abs(q[5] - x), abs(q[6] - y)) == 1
                    and r0 <= q[0] < r1]
            hits = [f for f in fires[(x, y)] if f[2] == dfn and f[3] == "builder_bot" and r0 <= f[0] < r1]
            inc = g.d["rounds"][min(r1, len(g.d["rounds"]) - 1)][dfn]["titanium_collected"] - g.d["rounds"][r0][dfn]["titanium_collected"]
            t = name[dfn]
            c = agg[t]
            c["n"] += 1
            c[how] += 1
            c["own_spike"] += bool(mine)
            c["bhits"] += len(hits)
            life[t].append((r1 - r0, inc / max(1, r1 - r0)))
            if mine:
                q = min(mine, key=lambda q: q[0])
                react[t].append(q[0] - r0)
                stock[t].append(g.d["rounds"][r0][dfn].get("titanium", 0))
            else:
                nostock[t].append(g.d["rounds"][r0][dfn].get("titanium", 0))
    print("defender          n killed removed alive  w/own_spike  builder_hits  median_life  income/round_while_up")
    for t, c in sorted(agg.items(), key=lambda kv: -kv[1]["n"]):
        L = sorted(a for a, b in life[t])
        I = sorted(b for a, b in life[t])
        print("%-16s %3d %6d %7d %5d %12d %13d %12d %8.1f" % (t[:16], c["n"], c["killed"], c["removed"], c["alive"],
                                                         c["own_spike"], c["bhits"], L[len(L) // 2], I[len(I) // 2]))
    print("defender          answer_round_q25/50/75   stock_at_place(answered med)  stock_at_place(unanswered med)")

    def q(v, f):
        v = sorted(v)
        return v[int(f * (len(v) - 1))] if v else -1
    for t in sorted(agg, key=lambda t: -agg[t]["n"]):
        print("%-16s %6d %4d %4d %20d %28d" % (t[:16], q(react[t], .25), q(react[t], .5), q(react[t], .75),
                                              q(stock[t], .5), q(nostock[t], .5)))


if __name__ == "__main__":
    main()
