"""Titanium each team puts into heals (1 Ti a heal), by what it heals and how far from its own core: does a team
keep a spike alive in a healing duel while its own lines are down? (lofoten vs Clankers, match 13186980 game 2: our
builders healed our spike at (17,12) 314 times from r203 while our trunk by the core stayed cut.)
  python3 heal_spend.py --study DIR --ours 'GLOB' DIR       (same inputs as cut_recovery.py)"""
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
    for p, na, nb, mp in games(sys.argv[1:]):
        g = Game(p)
        core = {c["team"]: tuple(c["pos"]) for c in g.d["header"]["cores"]}
        kind_at = {}
        for e in g.d["events"]:
            if e[1] == "heal":
                r, team, t = e[0], e[3], (e[6], e[7])
                k = kind_at.get((r, t))
                if k is None:
                    k = "?"
                    for i, (hp, dr, x, y) in g._snap[max(0, r - 1)].items():
                        lf = g.life.get(i)
                        if lf and (x, y) == t and lf["kind"] != "builder_bot":
                            k = lf["kind"]
                            break
                    kind_at[(r, t)] = k
                c = core[team]
                far = max(abs(t[0] - c[0] - 0.5), abs(t[1] - c[1] - 0.5)) > 8
                name = na if team == "A" else nb
                a = agg[name]
                a["heal"] += 1
                a["heal_" + ("spike" if k == "spike" else "other")] += 1
                if k == "spike" and far:
                    a["heal_spike_far"] += 1
        for name in (na, nb):
            agg[name]["games"] += 1
    print("%-16s %5s %8s %10s %14s %10s" % ("team", "games", "heal/g", "spike/g", "spike far/g", "other/g"))
    for name, a in sorted(agg.items(), key=lambda kv: -kv[1]["games"]):
        n = a["games"]
        print("%-16s %5d %8.0f %10.0f %14.0f %10.0f" % (name[:16], n, a["heal"] / n, a["heal_spike"] / n,
                                                       a["heal_spike_far"] / n, a["heal_other"] / n))


if __name__ == "__main__":
    main()
