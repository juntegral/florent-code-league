"""Spike duels: an enemy spike with at least one of our spikes on its 8 tiles. Per team (as the side answering the
enemy spike): how many own spikes stood beside it at the most, how many enemy builders healed it (heal events on it),
and how the duel ended (enemy spike dead / own spikes all dead / both standing at the end), with its length.
  python3 spike_duel.py --study DIR --ours 'GLOB' DIR"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402
from cut_recovery import games  # noqa: E402


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def main():
    agg = collections.defaultdict(lambda: collections.defaultdict(list))
    for p, na, nb, mp in games(sys.argv[1:]):
        g = Game(p)
        n = len(g._snap)
        healed = collections.Counter()
        for e in g.d["events"]:
            if e[1] == "heal":
                healed[(e[0], e[6], e[7])] += 1
        spikes = {}
        for r in range(n):
            for i, (hp, dr, x, y) in g._snap[r].items():
                lf = g.life.get(i)
                if lf and lf["kind"] == "spike":
                    s = spikes.setdefault(i, [lf["team"], (x, y), r, r])
                    s[3] = r
        for sid, (team, t, r0, r1) in spikes.items():
            ans = "B" if team == "A" else "A"
            name = na if ans == "A" else nb
            opp = [(j, s) for j, s in spikes.items() if s[0] == ans and cheb(s[1], t) == 1 and s[2] <= r1 and s[3] >= r0]
            if not opp:
                continue
            start = max(r0, min(s[2] for _, s in opp))
            most = 0
            for r in range(start, r1 + 1, 4):
                most = max(most, sum(1 for _, s in opp if s[2] <= r <= s[3]))
            heals = sum(healed.get((r, t[0], t[1]), 0) for r in range(start, r1 + 1))
            own_end = max(s[3] for _, s in opp)
            if r1 + 1 < n and r1 <= own_end:
                how = "killed"
            elif own_end + 1 < n and own_end < r1:
                how = "lost"
            else:
                how = "standing"
            agg[name][(min(most, 3), heals > 0)].append((how, r1 - start))
    print("team             own spikes beside | enemy healed? | duels  killed  lost  standing  median rounds")
    for name, d in sorted(agg.items(), key=lambda kv: -sum(len(v) for v in kv[1].values())):
        for key in sorted(d):
            v = d[key]
            c = collections.Counter(h for h, _ in v)
            ln = sorted(x for _, x in v)
            print("%-16s %17s | %13s | %5d  %6d  %4d  %8d  %5d" % (name[:16], "3+" if key[0] == 3 else key[0],
                                                                  "healed" if key[1] else "no", len(v), c["killed"],
                                                                  c["lost"], c["standing"], ln[len(ln) // 2]))


if __name__ == "__main__":
    main()
