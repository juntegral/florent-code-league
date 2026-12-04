"""Enemy spikes that cut our lines (server v148 burst). Standard library only.

  python3 -I experiments/2026-12-04-v148econ/spikes.py REPLAY...   (file <Opp>_<map>_<SEAT>.r26, SEAT = ours)

Per enemy spike that killed at least one of our line pieces (conveyor / harvester / splitter removed in a round the
spike fired and it is within Chebyshev 1): born, died, tile, Chebyshev distance to our core and theirs, line pieces it
killed (harvesters among them), first kill round, our builder attacks on it, hits it took. Then: our line pieces
placed on a tile within Chebyshev 1 of a live enemy spike (into its reach) and how many of those died to a spike;
our harvesters: placement round, tile, died round, killer; core tiles of both sides."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode  # noqa: E402

LINE = ("conveyor", "harvester", "splitter")


def ch(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


for path in sys.argv[1:]:
    base = os.path.basename(path)[:-4]
    us = base[-1]
    th = "B" if us == "A" else "A"
    d = decode(path, with_entities=True)
    ev, life = d["events"], d["lifetimes"]
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    cd = lambda p, t: min(ch(p, (cores[t][0] + a, cores[t][1] + b)) for a in (0, 1) for b in (0, 1))  # noqa: E731
    byr = {}
    for e in ev:
        byr.setdefault(e[0], []).append(e)
    lid = {lf["id"]: lf for lf in life}
    espk = [lf for lf in life if lf["team"] == th and lf["kind"] == "spike"]
    kills = {lf["id"]: [] for lf in espk}
    killed_by_spike = set()
    for e in ev:
        if e[1] != "remove" or e[3] != us or e[4] not in LINE:
            continue
        r, x, y = e[0], e[5], e[6]
        for f in byr.get(r, ()):
            if f[1] == "fire" and f[2] == th and f[3] == "spike" and ch((f[4], f[5]), (x, y)) <= 1:
                for lf in espk:
                    if (lf["x"], lf["y"]) == (f[4], f[5]) and lf["born"] <= r and (lf["died"] is None or lf["died"] >= r):
                        kills[lf["id"]].append((r, e[4], x, y))
                        killed_by_spike.add(e[2])
                        break
                break
    print("==", base, "our core", cores[us], "their core", cores[th])
    for lf in sorted(espk, key=lambda l: l["born"]):
        k = kills[lf["id"]]
        if not k:
            continue
        p = (lf["x"], lf["y"])
        att = sum(1 for e in ev if e[1] == "attack" and e[3] == us and (e[6], e[7]) == p and lf["born"] <= e[0] and
                  (lf["died"] is None or e[0] <= lf["died"]))
        hits = sum(1 for e in ev if e[1] == "damage" and e[2] == lf["id"])
        print("  spike %-8s born %4d died %5s d_ourcore %2d d_theircore %2d kills %3d (hv %d) first %4d | our attacks %d hits %d" % (
            p, lf["born"], lf["died"], cd(p, us), cd(p, th), len(k), sum(1 for z in k if z[1] == "harvester"), k[0][0], att, hits))
    # our line pieces placed into live enemy spike reach
    into, into_dead = 0, 0
    for e in ev:
        if e[1] != "place" or e[3] != us or e[4] not in LINE:
            continue
        r, x, y = e[0], e[5], e[6]
        if any(ch((lf["x"], lf["y"]), (x, y)) <= 1 and lf["born"] < r and (lf["died"] is None or lf["died"] > r) for lf in espk):
            into += 1
            if e[2] in killed_by_spike:
                into_dead += 1
    npl = sum(1 for e in ev if e[1] == "place" and e[3] == us and e[4] in LINE)
    print("  our line pieces placed %d, into live enemy spike reach %d (died to a spike %d); died to spikes total %d" % (
        npl, into, into_dead, len(killed_by_spike)))
    hv = [lf for lf in life if lf["team"] == us and lf["kind"] == "harvester"]
    print("  our harvesters (born tile died d_ourcore d_theircore spiked):",
          "; ".join("%d %s %s %d %d %s" % (lf["born"], (lf["x"], lf["y"]), lf["died"], cd((lf["x"], lf["y"]), us),
                                           cd((lf["x"], lf["y"]), th), "S" if lf["id"] in killed_by_spike else "-")
                    for lf in sorted(hv, key=lambda l: l["born"])[:12]))
