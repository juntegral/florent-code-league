#!/usr/bin/env python3
"""v109: slow turns (exec >= 5 ms) of a team by unit kind and birth round. Usage: python3 -I slow109.py REPLAY TEAM"""
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools", "replay"))
import decode as D  # noqa: E402

rp = D.read_replay(sys.argv[1])
tm = 1 if sys.argv[2] == "B" else 0
ents = {}
c = Counter()
ex = []
for r, turn in enumerate(rp.get("turns", [])):
    for u in turn.get("updates", []):
        if "place_entity" in u:
            e = u["place_entity"].get("entity", {})
            if e.get("id") not in ents:
                ents[e.get("id")] = (D._kind_of(e), e.get("team", 0), r)
        elif "bot_output" in u:
            bo = u["bot_output"]
            k = ents.get(bo.get("id"))
            if k and k[1] == tm and bo.get("exec_time_us", 0) >= 5000:
                c[(k[0], k[2])] += 1
                ex.append((bo.get("exec_time_us"), r, k[0], k[2]))
for k, v in c.most_common(12):
    print(k, v)
print(sorted(ex)[-8:])
