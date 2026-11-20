#!/usr/bin/env python3
"""The opponent's follow-up in the server games: after a HIT episode's first hit, does an enemy spike (or barrier) get
placed within Chebyshev 2 of the hit tile in the next 20 rounds, split by whether we healed the tile? (observational;
the puppet of branch_why.py can only replay such placements, not choose them). And for each killed tile: does an enemy
building stand on the killed tile within 10 rounds of the kill (then our rebuild there is barred, R-BLD-04)?
Usage: python3 -I experiments/2026-11-21-homecut-why/followup_spike.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tables import group  # noqa: E402
import exchange as X  # noqa: E402

rr = X.rr
eps = [json.loads(l) for l in open(os.path.join(HERE, "episodes.jsonl"))]
H = [o for o in eps if o["type"] == "HIT"]
games = {g["gid"]: g for g in rr.band_games()}
byg = {}
for o in H:
    byg.setdefault(o["gid"], []).append(o)
res = []
for gid, os_ in byg.items():
    g = games[gid]
    path = rr.open_game(g)
    them = rr.other(g["us"])
    D = rr.decode.decode(path)
    pl = [(e[0], e[4], e[5], e[6]) for e in D["events"] if e[1] == "place" and e[3] == them and e[4] in ("spike", "barrier")]
    for o in os_:
        t = o["tile"]
        f = [k for (r, k, x, y) in pl if o["first"] < r <= o["first"] + 20 and max(abs(x - t[0]), abs(y - t[1])) <= 2]
        occ = None
        if o["killed"]:
            k = o["loss"]["r"]
            occ = next((kk for (r, kk, x, y) in pl if k <= r <= k + 10 and [x, y] == t), None)
        res.append((group(o), o["heals"] > 0, "spike" in f, "barrier" in f, o["killed"], occ, o["killed"] and o["loss"]["drop"] > 0))
for grp in ("weak4_lost", "weak4_won", "5m_lev_won"):
    for hv in (True, False):
        R = [x for x in res if x[0] == grp and x[1] == hv]
        print("%-11s %-11s HIT episodes %3d: enemy spike within 2 in the next 20 rounds %3d, enemy barrier %3d" % (
            grp, "healed" if hv else "not healed", len(R), sum(1 for x in R if x[2]), sum(1 for x in R if x[3])))
for grp in ("weak4_lost", "weak4_won", "5m_lev_won"):
    K = [x for x in res if x[0] == grp and x[4]]
    C = [x for x in K if x[6]]
    print("%-11s killed tiles %3d: an enemy barrier on the killed tile within 10 rounds %3d, spike %d; of the %d cutting kills: barrier %d" % (
        grp, len(K), sum(1 for x in K if x[5] == "barrier"), sum(1 for x in K if x[5] == "spike"), len(C), sum(1 for x in C if x[5] == "barrier")))
