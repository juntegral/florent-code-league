#!/usr/bin/env python3
"""Why did local_guard not heal the hit tile in most HIT1 moments? For each HIT moment's local_guard branch replay
(scratch, not in the repo): per round from R+1 to the target's loss (or R+12), the target's HP, our builders within
r2 20 of the target (they can sense its damage, bots/_judge/chainguard.py _damaged), the nearest builder's Manhattan
distance, and every heal of ours that round with its target tile and distance to the hit tile.
Usage: python3 -I experiments/2026-11-21-homecut-why/diag_guard.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import branch_why as B  # noqa: E402

rr = B.rr
moms = [m for m in json.load(open(os.path.join(HERE, "moments.json"))) if m["type"] in ("HIT1", "HIT2")]
for m in moms:
    g = next(x for x in rr.band_games() if x["gid"] == m["gid"])
    rr.open_game(g)
    us = g["us"]
    t = tuple(m["tile"])
    loc = os.path.join(B.WORK, g["gid"], "R%d" % m["R"], "local_guard.replay26")
    D = rr.decode.decode(loc)
    lost = next((e[0] for e in D["events"] if e[1] == "remove" and e[3] == us and (e[5], e[6]) == t and e[0] > m["R"]), None)
    stop = lost if lost is not None else m["R"] + 12
    print("=" * 90)
    print("%s target %s lost r%s" % (m["label"], t, lost))
    hp = None
    for st in rr.G.iter_states(loc):
        r = st.r
        if r <= m["R"]:
            continue
        if r > stop:
            break
        evs = [e for e in D["events"] if e[0] == r]
        for e in evs:
            if e[1] == "damage" and e[3] == us and (e[5], e[6]) == t:
                hp = e[8]
        bs = st.bots[us]
        near = [b for b in bs if (b["x"] - t[0]) ** 2 + (b["y"] - t[1]) ** 2 <= 20]
        md = min((abs(b["x"] - t[0]) + abs(b["y"] - t[1]) for b in bs), default=None)
        heals = [(e[6], e[7], abs(e[6] - t[0]) + abs(e[7] - t[1])) for e in evs if e[1] == "heal" and e[3] == us]
        ehits = sum(1 for e in evs if e[1] == "attack" and e[3] != us and (e[6], e[7]) == t)
        print("  r%-4d hp %s enemy hits %d | our builders %d, sensing the tile %d, nearest %s | our heals %s" % (
            r, hp, ehits, len(bs), len(near), md, heals))
