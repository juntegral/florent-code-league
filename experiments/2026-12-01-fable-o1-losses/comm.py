#!/usr/bin/env python3
"""Our team's shared store (the replay's per-round `communication` array) for rounds R0..R1, printed when it changes.
  python3 -I comm.py REPLAY TEAM R0 R1"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools", "replay"))
import decode as D  # noqa: E402

rep, tm, r0, r1 = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
rp = D.read_replay(rep)
last = None
for r, turn in enumerate(rp.get("turns", [])):
    if r > r1:
        break
    for u in turn.get("updates", []):
        if "update_players" in u:
            p = u["update_players"].get("players", u["update_players"]).get(tm.lower())
            if p is None:
                continue
            c = p.get("communication")
            if c is not None and c != last and r >= r0:
                print(r, c)
            last = c if c is not None else last
