"""Enemy spikes within Chebyshev 5 of a defender's core that the defender answered with spikes beside them
(Chebyshev 1): how many of the defender's spikes stood beside it at its death or at the end, rounds from the first
answering spike to its end, and whether the defender healed its answering spikes (heal events on their tiles).
Question (2026-12-03): v16's side spikes leave the enemy spike standing ~120 rounds; top teams' enemy spikes by their
core live 28-35 rounds. One spike against one healed spike is slow for everyone (spike_duel.py); do the top teams put
two beside it, or heal?
  python3 answer_kill.py --ours 'GLOB' DIR | --local DIR"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402
from cut_recovery import games  # noqa: E402


def main():
    agg = collections.defaultdict(lambda: collections.defaultdict(list))
    for p, na, nb, mp in games(sys.argv[1:]):
        g = Game(p)
        n = len(g.d["rounds"])
        cores = {c["team"]: tuple(c["pos"]) for c in g.d["header"]["cores"]}
        name = {"A": na, "B": nb}
        place, gone = {}, {}
        heals = collections.defaultdict(list)
        for e in g.d["events"]:
            if e[1] == "place":
                place[e[2]] = e
            elif e[1] == "remove":
                gone[e[2]] = e[0]
            elif e[1] == "heal":
                heals[(e[3], e[6], e[7])].append(e[0])
        spikes = [e for e in place.values() if e[4] == "spike"]
        for e in spikes:
            att = e[3]
            dfn = "B" if att == "A" else "A"
            cx, cy = cores[dfn]
            x, y = e[5], e[6]
            if max(abs(x - cx), abs(y - cy)) > 5:
                continue
            r0, r1 = e[0], gone.get(e[2], n)
            mine = [q for q in spikes if q[3] == dfn and max(abs(q[5] - x), abs(q[6] - y)) == 1 and r0 <= q[0] < r1]
            if not mine:
                continue
            a0 = min(q[0] for q in mine)
            alive_end = sum(1 for q in mine if gone.get(q[2], n) >= r1 - 1)
            healed = sum(1 for q in mine for h in heals.get((dfn, q[5], q[6]), []) if q[0] <= h < r1)
            t = name[dfn]
            agg[t]["after"].append(r1 - a0)
            agg[t]["n_beside"].append(len(mine))
            agg[t]["alive_end"].append(alive_end)
            agg[t]["heals"].append(healed)
            agg[t]["killed"].append(r1 < n)

    def med(v):
        v = sorted(v)
        return v[len(v) // 2] if v else -1
    print("defender          answered  killed%  rounds_after_answer(q25/med/q75)  own_spikes_beside(mean)  heals_on_them(mean)")
    for t, d in sorted(agg.items(), key=lambda kv: -len(kv[1]["after"])):
        a = sorted(d["after"])
        q = lambda f: a[int(f * (len(a) - 1))]
        print("%-16s %8d %7.0f %10d %4d %4d %20.2f %18.1f" % (t[:16], len(a), 100 * sum(d["killed"]) / len(a), q(.25), q(.5),
                                                             q(.75), sum(d["n_beside"]) / len(a), sum(d["heals"]) / len(a)))


if __name__ == "__main__":
    main()
