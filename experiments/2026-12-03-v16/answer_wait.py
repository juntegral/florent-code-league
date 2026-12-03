"""Enemy spikes that killed an own piece: rounds from the first kill to the defender's first spike on its 8 tiles, and
whether the defender's stock could pay a spike (20 x scale, scale rebuilt from placements and removals as in spend.py)
during that wait: share of wait rounds with stock >= spike cost. Also Ti spent during the waits by use. Question (2026-12-03): v113's enemy spikes live a
median 125 rounds after they cut us (top teams 21-57); is the side spike late for lack of titanium or for another
reason (builders elsewhere, no tile)?
  python3 answer_wait.py --ours 'GLOB' DIR | --local DIR[,DIR]"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402
from cut_recovery import games  # noqa: E402
from spend import INC, BASE  # noqa: E402


def main():
    agg = collections.defaultdict(lambda: collections.defaultdict(list))
    for p, na, nb, mp in games(sys.argv[1:]):
        g = Game(p)
        n = len(g.d["rounds"])
        name = {"A": na, "B": nb}
        scale = {"A": [100] * (n + 1), "B": [100] * (n + 1)}
        cur = {"A": 100, "B": 100}
        kind_of, pos = {}, {}
        spikes = []
        ev = sorted(g.d["events"], key=lambda e: e[0])
        r_at = 0
        for e in ev:
            while r_at < e[0] and r_at <= n:
                for s in "AB":
                    scale[s][r_at] = cur[s]
                r_at += 1
            if e[1] == "place" and e[4] in INC:
                cur[e[3]] += INC[e[4]]
                kind_of[e[2]] = (e[3], e[4])
                pos[e[2]] = (e[5], e[6])
                if e[4] == "spike":
                    spikes.append(e)
            elif e[1] == "remove" and e[2] in kind_of:
                t, k = kind_of.pop(e[2])
                cur[t] -= INC[k]
        while r_at <= n:
            for s in "AB":
                scale[s][r_at] = cur[s]
            r_at += 1
        gone = {e[2]: e[0] for e in ev if e[1] == "remove"}
        # first own-piece kill by each enemy spike: an own piece removed at hp <= 0 within Chebyshev 1
        owned = {}
        for e in ev:
            if e[1] == "place":
                owned[e[2]] = e
        first_kill = {}
        for e in ev:
            if e[1] != "remove" or g.removed_hp.get((e[0], e[2]), 1) > 0:
                continue
            o = owned.get(e[2])
            if o is None:
                continue
            vic = o[3]
            for s in spikes:
                if s[3] == vic or s[2] in first_kill:
                    continue
                if s[0] <= e[0] < gone.get(s[2], n) and max(abs(s[5] - e[5]), abs(s[6] - e[6])) <= 1:
                    first_kill[s[2]] = (e[0], vic)
        for s in spikes:
            if s[2] not in first_kill:
                continue
            r0, dfn = first_kill[s[2]]
            r1 = gone.get(s[2], n - 1)
            ans = [q[0] for q in spikes if q[3] == dfn and q[0] >= s[0] and max(abs(q[5] - s[5]), abs(q[6] - s[6])) == 1]
            ra = min([a for a in ans if a >= r0], default=None)
            end = min(ra if ra is not None else r1, r1)
            rich = 0
            for r in range(r0, max(r0 + 1, end)):
                if r >= n:
                    break
                if g.d["rounds"][r][dfn]["titanium"] >= 20 * scale[dfn][r] // 100:
                    rich += 1
            d = agg[name[dfn]]
            for q in ev:
                if r0 <= q[0] < end:
                    if q[1] == "place" and q[3] == dfn and q[4] in INC:
                        d["sp_" + q[4]].append(BASE[q[4]] * scale[dfn][q[0]] // 100)
                    elif q[1] == "heal" and q[3] == dfn:
                        d["sp_heal"].append(1)
                    elif q[1] == "attack" and q[3] == dfn:
                        d["sp_hit"].append(2)
            d["wr"].append(end - r0)
            d["wait"].append((ra - r0) if ra is not None else None)
            d["rich"].append(rich / max(1, end - r0))
    print("defender          n  answered%  wait_med(answered)  share of wait rounds able to pay a spike (med)")
    for t, d in sorted(agg.items(), key=lambda kv: -len(kv[1]["wait"])):
        k = len(d["wait"])
        w = sorted(x for x in d["wait"] if x is not None)
        rr = sorted(d["rich"])
        print("%-16s %4d %9.0f %15d %20.2f" % (t[:16], k, 100 * len(w) / k, w[len(w) // 2] if w else -1, rr[len(rr) // 2]))
        wr = sum(d["wr"]) or 1
        print("    Ti spent per 100 wait rounds: " + " ".join("%s %.0f" % (x[3:], 100 * sum(v) / wr) for x, v in
              sorted(d.items(), key=lambda kv: -sum(kv[1]) if kv[0].startswith("sp_") else 0) if x.startswith("sp_")))


if __name__ == "__main__":
    main()
