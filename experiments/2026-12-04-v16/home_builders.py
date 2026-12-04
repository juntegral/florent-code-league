"""Builders at home against Clankers on contested maps (2026-12-04): per side, at r100/150/200, own builders nearer
to the own core than to the enemy core, and own builders within Chebyshev 6 of the own core. Server v119 aland: all
five of ours at x>=7 from r100 to r300 while Clankers spikes stood 2 tiles from our core.
  python3 -I home_builders.py TOPDIR OURDIR"""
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
    out = {}
    for rr in (100, 150, 200):
        if rr >= len(g.d["rounds"]):
            continue
        bs = [(e["x"], e["y"]) for e in g.entities(rr) if e["team"] == t and e["kind"] == "builder_bot"]
        out["n%d" % rr] = len(bs)
        out["half%d" % rr] = sum(1 for x, y in bs if abs(x - ax) + abs(y - ay) < abs(x - bx) + abs(y - by))
        out["near%d" % rr] = sum(1 for x, y in bs if max(abs(x - ax), abs(y - ay)) <= 7)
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
    ks = [k % r for r in (100, 150, 200) for k in ("n%d", "half%d", "near%d")]
    print("side           n  " + " ".join("%7s" % k for k in ks))
    for t, v in sorted(rows.items(), key=lambda kv: -len(kv[1])):
        print("%-14s %2d  " % (t[:14], len(v)) + " ".join("%7.1f" % (sum(a.get(k, 0) for a in v) / len(v)) for k in ks))


if __name__ == "__main__":
    main()
