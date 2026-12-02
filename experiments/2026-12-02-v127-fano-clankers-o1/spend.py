#!/usr/bin/env python3
"""Where our titanium went: per window, our builds by kind (place events), heals, builder attacks, the stock, Ti collected,
our harvesters alive (and connected count is not computed). python3 -I spend.py REPLAY OUR_SEAT [END]"""
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools", "replay"))
import decode as D  # noqa: E402

p, us = sys.argv[1], sys.argv[2]
end = int(sys.argv[3]) if len(sys.argv) > 3 else 300
d = D.decode(p, with_entities=True)
rs = d["rounds"]
ev = d["events"]
W = ((0, 30), (31, 60), (61, 100), (101, 200), (201, 300), (301, 500), (501, 1000))
for a, b in W:
    if a > end or a >= len(rs):
        break
    b = min(b, len(rs) - 1)
    pl = Counter(e[4] for e in ev if e[1] == "place" and e[3] == us and a <= e[0] <= b)
    heals = sum(rs[r][us]["heals"] for r in range(a, b + 1))
    att = sum(rs[r][us]["attacks"] for r in range(a, b + 1))
    print("r%d-%d builds %s heals %d attacks %d | stock end %d, Ti col %d, harvesters %d, spikes %d" % (
        a, b, dict(pl), heals, att, rs[b][us]["titanium"], rs[b][us]["titanium_collected"],
        rs[b][us]["kinds"].get("harvester", 0), rs[b][us]["kinds"].get("spike", 0)))
