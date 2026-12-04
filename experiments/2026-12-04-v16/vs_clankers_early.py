"""Early economy against Clankers (2026-12-04, user: keep pushing to win). Server v119 lost 7/7 to Clankers by
collected titanium, 200-1,500 against 12,000-22,000 on contested maps. Per side facing Clankers, rounds 0-300:
harvesters built / lost, conveyors built / lost, spikes, mines, launchers, builders, titanium collected at r100/200/300,
and the first round a harvester of that side is lost. Top teams from top-vs-top replays; ours from given replays.
  python3 -I vs_clankers_early.py TOPDIR OURDIR"""
import collections
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402

CONTESTED = {"tjorn", "lofoten", "aland", "fano", "dovre"}


def stats(path, t, maxr=300):
    g = Game(path)
    R = g.d["rounds"]
    pl = collections.Counter(e[4] for e in g.d["events"] if e[1] == "place" and e[3] == t and e[0] < maxr)
    lo = collections.Counter(e[4] for e in g.d["events"] if e[1] == "remove" and e[3] == t and e[0] < maxr)
    fl = next((e[0] for e in g.d["events"] if e[1] == "remove" and e[3] == t and e[4] == "harvester"), None)
    col = [R[min(x, len(R) - 1)][t]["titanium_collected"] for x in (100, 200, 300)]
    return pl, lo, fl, col


def med(v):
    v = sorted(v)
    return v[len(v) // 2] if v else -1


def main():
    top, ours = sys.argv[1], sys.argv[2]
    rows = collections.defaultdict(list)
    for ip in glob.glob(os.path.join(top, "mi_*.json")):
        try:
            d = json.load(open(ip))
        except ValueError:
            continue
        m = d.get("match", {})
        names = {"A": m.get("teamAName"), "B": m.get("teamBName")}
        if "Clankers" not in names.values():
            continue
        side = "A" if names["B"] == "Clankers" else "B"
        for gm in d.get("games", []):
            if gm["mapName"] not in CONTESTED:
                continue
            p = os.path.join(top, "rep", "%s_%d.r26" % (m["id"][:8], gm["gameNumber"]))
            if os.path.exists(p):
                rows[names[side]].append(stats(p, side))
    for p in glob.glob(os.path.join(ours, "Clankers_*.r26")):
        mp = os.path.basename(p).split("_")[1]
        if mp in CONTESTED:
            rows["US v119"].append(stats(p, p[-5]))
    keys = ("harvester", "conveyor", "spike", "mine", "launcher", "builder_bot")
    print("side            n  " + "  ".join("%s pl/lost" % k[:5] for k in keys) + "  first_harv_lost  coll r100/200/300 (med)")
    for t, v in sorted(rows.items(), key=lambda kv: -len(kv[1])):
        n = len(v)
        cells = "  ".join("%5.1f/%-4.1f" % (sum(a[0][k] for a in v) / n, sum(a[1][k] for a in v) / n) for k in keys)
        print("%-14s %3d  %s  %6s  %s" % (t[:14], n, cells, med([a[2] if a[2] is not None else 999 for a in v]),
                                       [med([a[3][i] for a in v]) for i in range(3)]))


if __name__ == "__main__":
    main()
