"""Early spending in the enemy half against Clankers on contested maps (2026-12-04): per side, before r100, own
pieces placed nearer the enemy core than the own core (spikes, mines, launchers, all kinds), own builders in the enemy
half at r30/r50/r80, and titanium collected at r100. Server v120 lofoten A: two of five builders placed spikes by the
Clankers core at r28 and r60 (both dead in 20 rounds), Ti 1 at r40, home harvesters lost r47-r56.
  python3 -I early_raid.py TOPDIR OURDIR [OURDIR...]"""
import collections
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402

CONTESTED = {"tjorn", "lofoten", "aland", "fano", "dovre"}


def one(path, t):
    g = Game(path)
    th = "B" if t == "A" else "A"
    cores = {c["team"]: tuple(c["pos"]) for c in g.d["header"]["cores"]}
    (ax, ay), (bx, by) = cores[t], cores[th]

    def far(x, y):
        return abs(x - bx) + abs(y - by) < abs(x - ax) + abs(y - ay)
    out = collections.Counter()
    for e in g.d["events"]:
        if e[0] >= 100:
            break
        if e[1] == "place" and e[3] == t and e[4] != "builder_bot":
            out["all"] += 1
            if far(e[5], e[6]):
                out["far_all"] += 1
                if e[4] in ("spike", "mine", "launcher"):
                    out["far_" + e[4]] += 1
    for rr in (30, 50, 80):
        bs = [(e["x"], e["y"]) for e in g.entities(rr) if e["team"] == t and e["kind"] == "builder_bot"]
        out["bfar%d" % rr] = sum(1 for x, y in bs if far(x, y))
        out["b%d" % rr] = len(bs)
    out["coll100"] = g.d["rounds"][100][t]["titanium_collected"]
    return out


def main():
    top = sys.argv[1]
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
            p = os.path.join(top, "rep", "%s_%d.r26" % (m["id"][:8], gm["gameNumber"]))
            if gm["mapName"] in CONTESTED and os.path.exists(p):
                rows[names[side]].append(one(p, side))
    for od in sys.argv[2:]:
        for p in glob.glob(os.path.join(od, "Clankers_*.r26")):
            if os.path.basename(p).split("_")[1] in CONTESTED:
                rows["US " + os.path.basename(od.rstrip("/"))[:4]].append(one(p, p[-5]))
    ks = ("all", "far_all", "far_spike", "far_mine", "far_launcher", "b30", "bfar30", "bfar50", "bfar80", "coll100")
    print("side           n  " + " ".join("%9s" % k for k in ks))
    for t, v in sorted(rows.items(), key=lambda kv: -len(kv[1])):
        print("%-14s %2d  " % (t[:14], len(v)) + " ".join("%9.1f" % (sum(a[k] for a in v) / len(v)) for k in ks))


if __name__ == "__main__":
    main()
