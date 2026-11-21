#!/usr/bin/env python3
"""Who damaged our core in the Big O games lost by core destruction (v11 hallands, heimaey; v4d's too, for the shape):
enemy builder attacks on our core tiles and enemy turret shots on them, per 25-round window, from the replay.
  python3 -I experiments/2026-11-21-v11-server/core_kill.py > core_kill.txt"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import games_v11  # noqa: E402
import rr  # noqa: E402

for g in games_v11.games():
    if g["opponent"] != "Big O" or g["won"] or g.get("win_condition") != "core_destroyed":
        continue
    path = rr.open_game(g)
    D = rr.decode.decode(path, with_entities=True)
    us = g["us"]
    them = "B" if us == "A" else "A"
    cx, cy = next(c for c in D["header"]["cores"] if c["team"] == us)["pos"]
    fp = set((cx + a, cy + b) for a in (0, 1) for b in (0, 1))
    c = collections.Counter()
    first = None
    for ev in D["events"]:
        if ev[1] == "attack" and ev[3] == them and (ev[6], ev[7]) in fp:
            c[(ev[0] // 25 * 25, "builder")] += 1
            first = first if first is not None else ev[0]
        elif ev[1] == "fire" and ev[2] == them and (ev[6], ev[7]) in fp:
            c[(ev[0] // 25 * 25, ev[3])] += 1
            first = first if first is not None else ev[0]
    hp = [(r, D["rounds"][r][us]["core_hp"]) for r in range(0, len(D["rounds"]), 25)]
    eb = [(r, D["rounds"][r][them]["kinds"].get("builder_bot", 0), D["rounds"][r][us]["kinds"].get("builder_bot", 0))
          for r in range(0, len(D["rounds"]), 100)]
    print("%s %s %s#%s end r%d: first core hit r%s; hits by window %s" % (
        games_v11.NAME[g["version"]], g["map"], g["match_id"][:8], g["n"], len(D["rounds"]) - 1, first, sorted(c.items())))
    print("    core hp every 25: %s" % [h for h in hp if h[1] < 500][:12])
    print("    builders (round, theirs, ours) every 100: %s" % eb)
