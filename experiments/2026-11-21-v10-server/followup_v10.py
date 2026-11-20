#!/usr/bin/env python3
"""The opponent's reply to our answers on v10's server games (P17 of docs/selection-argument-homecut.md was "미확인" because
the 180 games had one policy). (a) The detector of experiments/2026-11-21-homecut-why/followup_spike.py, unchanged
definitions, on episodes_v10.jsonl: after a HIT episode's first hit, an enemy spike / barrier placed within Chebyshev 2
of the tile in the next 20 rounds, healed vs not healed; an enemy barrier on a killed tile within 10 rounds. Groups as
tables.group (weak4_lost, weak4_won, 5m_lev_won, ...). (b) v10's rebuilds within 2 rounds of a kill (scene_server.jsonl
rebuild2): the rebuilt tile lost again within 20 rounds, and an enemy building placed on that tile later (none can be:
R-BLD-04) is not counted.
  python3 -I experiments/2026-11-21-v10-server/followup_v10.py > followup_v10.txt"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-21-homecut-why"))
sys.path.insert(0, HERE)
from tables import group  # noqa: E402
import exchange as X  # noqa: E402
import scene_server  # noqa: E402

rr = X.rr
eps = [json.loads(l) for l in open(os.path.join(HERE, "episodes_v10.jsonl"))]
H = [o for o in eps if o["type"] == "HIT"]
games = {g["gid"]: g for g in scene_server.games() if g["version"] == 9}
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
print("(a) followup_spike.py's detector on v10 (version 9) server games")
for grp in sorted(set(x[0] for x in res)):
    for hv in (True, False):
        R = [x for x in res if x[0] == grp and x[1] == hv]
        print("%-11s %-11s HIT episodes %3d: enemy spike within 2 in the next 20 rounds %3d, enemy barrier %3d" % (
            grp, "healed" if hv else "not healed", len(R), sum(1 for x in R if x[2]), sum(1 for x in R if x[3])))
for grp in sorted(set(x[0] for x in res)):
    K = [x for x in res if x[0] == grp and x[4]]
    C = [x for x in K if x[6]]
    print("%-11s killed tiles %3d: an enemy barrier on the killed tile within 10 rounds %3d, spike %d; of the %d cutting kills: barrier %d" % (
        grp, len(K), sum(1 for x in K if x[5] == "barrier"), sum(1 for x in K if x[5] == "spike"), len(C), sum(1 for x in C if x[5] == "barrier")))
print("\n(b) v10 rebuilds within 2 rounds of a kill (scene_server.jsonl rebuild2)")
rows = [json.loads(l) for l in open(os.path.join(HERE, "scene_server.jsonl"))]
tot = again = 0
for s in rows:
    if s["meta"]["version"] != 9:
        continue
    for k in s["rebuild2"]:
        if not k["rebuilt2"]:
            continue
        tot += 1
        if any(kl["x"] == k["x"] and kl["y"] == k["y"] and k["place_r"] < kl["r"] <= k["place_r"] + 20 for kl in s["kills"]):
            again += 1
print("rebuilt within 2 rounds %d; lost again on the same tile within 20 rounds %d" % (tot, again))
