#!/usr/bin/env python3
"""v109: which units of a team timed out. Usage: python3 -I tle109.py REPLAY TEAM"""
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools", "replay"))
import decode as D  # noqa: E402

d = D.decode(sys.argv[1], with_entities=True)
tm = sys.argv[2]
life = {l["id"]: l for l in d["lifetimes"]}
c = Counter()
rr = []
for e in d["events"]:
    if e[1] == "tle" and e[3] == tm:
        c[(e[2], e[4])] += 1
        rr.append(e[0])
print(d["result"]["winner"], d["result"]["turns"], "tle", len(rr), "max_exec", d["result"]["max_exec_us"], "slow5ms",
      d["result"]["slow_turns_5ms"])
for k, v in c.most_common(6):
    l = life[k[0]]
    print(k, v, "born", l["born"], "died", l["died"], "last", l["last_x"], l["last_y"])
print(rr[:10], rr[-5:])
