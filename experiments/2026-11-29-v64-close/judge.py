#!/usr/bin/env python3
"""v64 per-map judgment from run.py lines (RES files) and their replays (REP): for each map and opponent kind (tfxh proxy,
rusht, cutt, v60 mirror), wins of the new arm (v64/) and of the base (base/v60 as `us`) over the same seats and seeds;
for the proxy also the switch signature: the round of the proxy's first sentinel that reaches my core, the rounds such
sentinels stood before r150, and our mines that went off before r100.
  python3 -I judge.py REP RES..."""
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

rep = sys.argv[1]
rows = []
for f in sys.argv[2:]:
    rows += [json.loads(l) for l in open(f)]


def core_tiles(hd, team):
    for c in hd["cores"]:
        if c["team"] == team:
            x, y = c["pos"]
            return {(x + i, y + j) for i in (0, 1) for j in (0, 1)}
    return set()


DIRS = [(0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)]


def reaches(x, y, tiles):
    for dx, dy in DIRS:
        for k in range(1, 6):
            if (k * dx) ** 2 + (k * dy) ** 2 > 32:
                break
            if (x + k * dx, y + k * dy) in tiles:
                return True
    return False


def sig(o, us):
    tag = "%s_s%s_%s_%s" % (o["map"], o["seed"], o["A"].replace("/", "-"), o["B"].replace("/", "-"))
    d = decode.decode(os.path.join(rep, tag + ".replay26"))
    th = "B" if us == "A" else "A"
    mine = core_tiles(d["header"], us)
    born = {}
    first, up, boom = None, 0, 0
    for e in d["events"]:
        if e[1] == "place" and e[3] == th and e[4] == "sentinel" and reaches(e[5], e[6], mine):
            born[e[2]] = e[0]
            first = e[0] if first is None else first
        elif e[1] == "remove" and e[2] in born:
            up += min(e[0], 150) - min(born.pop(e[2]), 150)
        elif e[1] == "mine" and e[0] < 100:
            boom += 1
    up += sum(max(0, 150 - b) for b in born.values())
    return first, up, boom


cell = defaultdict(lambda: {"v64": [], "base": []})
for o in rows:
    if "cond" not in o:
        print("FAIL", o)
        continue
    sides = {"A": o["A"], "B": o["B"]}
    for us in "AB":
        th = "B" if us == "A" else "A"
        arm = sides[us].split("/")[0]
        if arm not in ("v64", "base") or sides[us].split("/")[1] != "v60":
            continue
        opp = sides[th]
        if arm == "base" and opp == "v64/v60":
            continue                     # the v64-vs-base games count for v64 (mirror kind)
        kind = "tfxh" if opp.startswith("px/tfxh") else opp.split("/")[-1]
        if kind == "v60":
            kind = "mirror"
        res = {"seat": us, "seed": o["seed"], "w": o["winner"] == us, "r": o["rounds"], "cond": o["cond"][:4],
               "ti": o["ti_" + us], "tth": o["ti_" + th], "err": o["err"][us] + o["err"][th], "tle": o["tle"][us] + o["tle"][th]}
        if kind == "tfxh":
            res["sig"] = sig(o, us)
        cell[(o["map"], kind)][arm].append(res)
        if arm == "base" and kind == "mirror" and opp == "base/v60" and us == "B":
            pass
tot_err = sum(r["err"] + r["tle"] for c in cell.values() for a in c.values() for r in a)
for (m, kind), c in sorted(cell.items()):
    line = "%-8s %-7s" % (m, kind)
    for arm in ("v64", "base"):
        rs = sorted(c[arm], key=lambda r: (r["seed"], r["seat"]))
        w = sum(r["w"] for r in rs)
        det = " ".join("%s%s:%s%s" % (r["seat"], r["seed"], "W" if r["w"] else "L", r["r"]) for r in rs)
        line += " | %s %d/%d %s" % (arm, w, len(rs), det)
        if kind == "tfxh":
            line += " sig " + " ".join("%s%s:%s/%d/%d" % (r["seat"], r["seed"], r["sig"][0], r["sig"][1], r["sig"][2]) for r in rs)
    print(line)
print("errors+tle over all games:", tot_err)
