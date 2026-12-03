"""What a team does while its income is stopped (no titanium delivered for 25+ rounds after r50, an own harvester
standing), until delivery resumes: per stop, its length and the team's actions in it: conveyors placed on tiles that
held an own conveyor before the stop (rebuild) or on new tiles (reroute), spikes placed, harvesters placed, enemy
spikes killed, own builders alive. Per team: stops per game, median length, and actions per stop (means), split by
stops that ended within 100 rounds and stops that did not.
  python3 stop_actions.py --study DIR --ours 'GLOB' DIR"""
import collections
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402
from cut_recovery import games  # noqa: E402

KEYS = ("rebuild", "reroute", "spike", "harv", "espike_killed", "bots")


def stops(col, n0=50):
    out = []
    r = n0
    nr = len(col)
    while r < nr - 25:
        if col[r + 25] == col[r]:
            k = r + 25
            while k < nr and col[k] == col[r]:
                k += 1
            out.append((r, k, k < nr))
            r = k
        else:
            r += 1
    return out


def main():
    agg = collections.defaultdict(lambda: {"games": 0, "fast": [], "slow": []})
    for p, na, nb, mp in games(sys.argv[1:]):
        g = Game(p)
        n = len(g._snap)
        for side, name in (("A", na), ("B", nb)):
            other = "B" if side == "A" else "A"
            a = agg[name]
            a["games"] += 1
            col = [g.d["rounds"][r][side]["titanium_collected"] for r in range(len(g.d["rounds"]))]
            for r0, r1, ended in stops(col):
                if not any(g.life.get(i, {}).get("team") == side and g.life[i]["kind"] == "harvester" for i in g._snap[r0]):
                    continue
                before = set()
                for rr in range(max(0, r0 - 30), r0 + 1):
                    for i, (hp, dr, x, y) in g._snap[rr].items():
                        lf = g.life.get(i)
                        if lf and lf["team"] == side and lf["kind"] in ("conveyor", "splitter"):
                            before.add((x, y))
                c = collections.Counter()
                for e in g.d["events"]:
                    if not (r0 <= e[0] < min(r1, n)):
                        continue
                    if e[1] == "place" and e[3] == side:
                        t = (e[5], e[6])
                        if e[4] in ("conveyor", "splitter"):
                            c["rebuild" if t in before else "reroute"] += 1
                        elif e[4] == "spike":
                            c["spike"] += 1
                        elif e[4] == "harvester":
                            c["harv"] += 1
                    elif e[1] == "remove" and e[3] == other and e[4] == "spike":
                        c["espike_killed"] += 1
                c["bots"] = sum(1 for i in g._snap[min(r0, n - 1)] if g.life.get(i, {}).get("team") == side
                                and g.life[i]["kind"] == "builder_bot")
                c["len"] = r1 - r0
                (a["fast"] if ended and r1 - r0 <= 100 else a["slow"]).append(c)
    print("team             games stops/g  fast(<=100r) / slow | per stop means: " + " ".join(KEYS))
    for name, a in sorted(agg.items(), key=lambda kv: -kv[1]["games"]):
        for lab in ("fast", "slow"):
            v = a[lab]
            if not v:
                continue
            print("%-16s %5d %6.2f  %-5s n %4d len med %4d | %s" % (
                name[:16], a["games"], (len(a["fast"]) + len(a["slow"])) / a["games"], lab, len(v),
                statistics.median(x["len"] for x in v), " ".join("%5.1f" % statistics.mean(x[k] for x in v) for k in KEYS)))


if __name__ == "__main__":
    main()
