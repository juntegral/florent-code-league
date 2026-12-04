"""Our heals on our own spikes that stand beside an enemy spike: was the heal needed to win the strike race?
A spike strikes all 8 neighbours for SPIKE_DAMAGE 12 every SPIKE_FIRE_COOLDOWN 4 rounds (docs/florent-docs.md 1708).
With n of our spikes beside enemy spike e (HP he) and e beside our spike s (HP hs, hit by k enemy spikes):
strikes to kill e = ceil(he / (12 n)), strikes to kill s = ceil(hs / (12 k)). "needless": ours win by 2+ strikes without
the heal (one strike of slack for the reload timing). HP from the replay's damage events (HP after) and heals (+4, cap).
  python3 -I tendneed.py REPLAY..."""
import collections
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode  # noqa: E402


def seat_of(p):
    b = os.path.basename(p)[:-4].split("_")
    return b[-1] if b[-1] in ("A", "B") else b[-3]


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def main():
    tot = collections.Counter()
    for p in sys.argv[1:]:
        us = seat_of(p)
        them = "B" if us == "A" else "A"
        d = decode(p, with_entities=True)
        life = d["lifetimes"]
        spikes = [l for l in life if l["kind"] == "spike"]
        hp = {}
        by_r = collections.defaultdict(list)
        for e in d["events"]:
            by_r[e[0]].append(e)

        def alive(l, r):
            return l["born"] <= r and (l["died"] is None or l["died"] > r)
        c = collections.Counter()
        for r in sorted(by_r):
            for e in by_r[r]:
                if e[1] == "place" and e[4] == "spike":
                    hp[(e[5], e[6])] = e[7]
                elif e[1] == "damage" and e[4] == "spike":
                    hp[(e[5], e[6])] = e[8]
            for e in by_r[r]:
                if e[1] != "heal" or e[3] != us:
                    continue
                t = (e[6], e[7])
                s = [l for l in spikes if l["team"] == us and (l["x"], l["y"]) == t and alive(l, r)]
                if not s:
                    continue
                es = [l for l in spikes if l["team"] == them and alive(l, r) and cheb((l["x"], l["y"]), t) == 1]
                if not es:
                    c["heal_no_enemy_beside"] += 1
                    continue
                hs = hp.get(t, 40)
                k = len(es)
                worst = 0
                for el in es:
                    ep = (el["x"], el["y"])
                    n = sum(1 for l in spikes if l["team"] == us and alive(l, r) and cheb((l["x"], l["y"]), ep) == 1)
                    he = hp.get(ep, 40)
                    worst = max(worst, -(-he // (12 * max(1, n))))
                ks = -(-hs // (12 * k))
                c["heals"] += 1
                if worst + 2 <= ks:
                    c["needless"] += 1
                hp[t] = min(40, hs + 4)
        tot.update(c)
        print("%-28s %s" % (os.path.basename(p), dict(c)))
    print("TOTAL", dict(tot))


main()
