"""Against Clankers on contested maps (2026-12-04): per defending side, by r60 / r100 / r150, own mines on a tile
Chebyshev 1 from an own standing harvester; Clankers spikes placed Chebyshev 1 from the side's harvesters before r150;
harvesters lost before r150; titanium collected at r150. Do top teams guard harvester sides with mines, and does it keep
Clankers' spikes off? Server v119 lost its home harvesters at r49 on lofoten to one spike.
  python3 -I harv_guard.py TOPDIR OURDIR"""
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
    out = {}
    for rr in (60, 100, 150):
        ents = g.entities(min(rr, len(g.d["rounds"]) - 1))
        hv = {(e["x"], e["y"]) for e in ents if e["team"] == t and e["kind"] == "harvester"}
        mn = {(e["x"], e["y"]) for e in ents if e["team"] == t and e["kind"] == "mine"}
        out["guard%d" % rr] = sum(1 for (x, y) in mn if any(max(abs(x - a), abs(y - b)) == 1 for a, b in hv))
        out["harv%d" % rr] = len(hv)
    hist = set()
    spk = 0
    for e in g.d["events"]:
        if e[0] >= 150:
            break
        if e[1] == "place" and e[3] == t and e[4] == "harvester":
            hist.add((e[5], e[6]))
        if e[1] == "place" and e[3] == th and e[4] == "spike" and any(
                max(abs(e[5] - a), abs(e[6] - b)) == 1 for a, b in hist):
            spk += 1
    out["espk"] = spk
    out["lost"] = sum(1 for e in g.d["events"] if e[1] == "remove" and e[3] == t and e[4] == "harvester" and e[0] < 150)
    out["coll150"] = g.d["rounds"][min(150, len(g.d["rounds"]) - 1)][t]["titanium_collected"]
    return out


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
            p = os.path.join(top, "rep", "%s_%d.r26" % (m["id"][:8], gm["gameNumber"]))
            if gm["mapName"] in CONTESTED and os.path.exists(p):
                rows[names[side]].append(one(p, side))
    for p in glob.glob(os.path.join(ours, "Clankers_*.r26")):
        if os.path.basename(p).split("_")[1] in CONTESTED:
            rows["US v119"].append(one(p, p[-5]))
    ks = ("harv60", "guard60", "harv100", "guard100", "guard150", "espk", "lost", "coll150")
    print("side           n  " + " ".join("%8s" % k for k in ks) + "   (means)")
    for t, v in sorted(rows.items(), key=lambda kv: -len(kv[1])):
        print("%-14s %2d  " % (t[:14], len(v)) + " ".join("%8.1f" % (sum(a[k] for a in v) / len(v)) for k in ks))


if __name__ == "__main__":
    main()
