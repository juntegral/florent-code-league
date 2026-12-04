"""Starvation trap check (v148 server burst): per game, from r0 to the end, rounds where our stock covers a harvester,
a harvester + defense.reserve's sentinel part (min(220, sentinel+10), alarm on), and + a spike too (spike_need); our max
stock after r150; our spend by kind after r150 (engine scale rule as econ.py); harvesters we built after r150.
  python3 -I trap.py REPLAY..."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode
BASE = {"conveyor": 3, "splitter": 6, "harvester": 20, "barrier": 3, "gunner": 20, "sentinel": 30, "launcher": 20,
        "spike": 20, "builder_bot": 30, "mine": 6}
INC = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10,
       "builder_bot": 20, "gunner": 20, "sentinel": 20}
T0 = 150
for p in sys.argv[1:]:
    us = p[-5]
    d = decode(p)
    byr = {}
    for e in d["events"]:
        byr.setdefault(e[0], []).append(e)
    inc, alive, sp, c1, c2, c3, mx, nh = 0, {}, {}, 0, 0, 0, 0, 0
    for r, row in enumerate(d["rounds"]):
        for e in byr.get(r, ()):
            if e[1] == "place" and e[3] == us and e[4] in BASE:
                if r >= T0:
                    sp[e[4]] = sp.get(e[4], 0) + (100 + inc) * BASE[e[4]] // 100
                    nh += e[4] == "harvester"
                inc += INC[e[4]]; alive[e[2]] = e[4]
            elif e[1] == "remove" and e[3] == us and e[2] in alive:
                inc -= INC[alive.pop(e[2])]
            elif e[1] in ("attack", "heal") and e[3] == us and r >= T0:
                sp[e[1]] = sp.get(e[1], 0) + (2 if e[1] == "attack" else 1)
        ti = row[us]["titanium"]
        hc, sc, kc = (100 + inc) * 20 // 100, (100 + inc) * 30 // 100, (100 + inc) * 20 // 100
        c1 += ti >= hc; c2 += ti >= hc + min(220, sc + 10); c3 += ti >= hc + min(220, sc + 10) + kc
        if r >= T0: mx = max(mx, ti)
    n = len(d["rounds"])
    print("%-24s rounds %d stock>=hv %d >=hv+sent_res %d >=hv+sent+spike %d | max stock after r%d %d | harvesters after %d | spend after: %s total %d" % (
        os.path.basename(p)[:-4], n, c1, c2, c3, T0, mx, nh, " ".join("%s %d" % kv for kv in sorted(sp.items(), key=lambda kv: -kv[1])), sum(sp.values())))
