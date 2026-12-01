#!/usr/bin/env python3
"""Print the tile grid and cores of one replay (tile enum codes as one char).  python3 -I mapgrid.py REPLAY"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools", "replay"))
import decode as D  # noqa: E402

d = D.decode(sys.argv[1])
h = d["header"]
print({k: h[k] for k in h if k != "rows"})
print("   " + "".join(str(x % 10) for x in range(len(h["rows"][0]))))
for y, row in enumerate(h["rows"]):
    print("%2d " % y + "".join(str(t)[0] for t in row))
