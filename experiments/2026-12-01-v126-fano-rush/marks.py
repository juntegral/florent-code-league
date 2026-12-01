#!/usr/bin/env python3
"""Count our `DL land.intercept` marks per kept replay: python3 -I marks.py SEAT REPLAY [REPLAY...] (prints the files
with a mark and the total of files without)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools", "replay"))
import decode as D  # noqa: E402

seat = sys.argv[1]
none = 0
for p in sys.argv[2:]:
    n = sum(e[5].count("DL land.intercept") for e in D.decode(p)["events"]
            if e[1] == "stdout" and e[3] == seat)
    if n:
        print(os.path.basename(p), n)
    else:
        none += 1
print("files without a mark:", none, "of", len(sys.argv) - 2)
