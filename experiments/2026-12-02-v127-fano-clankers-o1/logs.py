#!/usr/bin/env python3
"""Our bot's stdout lines kept in a local replay (events 'stdout'), filtered: python3 -I logs.py REPLAY SEAT REGEX [R0 R1]"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools", "replay"))
import decode as D  # noqa: E402

p, seat, pat = sys.argv[1], sys.argv[2], re.compile(sys.argv[3])
r0 = int(sys.argv[4]) if len(sys.argv) > 4 else 0
r1 = int(sys.argv[5]) if len(sys.argv) > 5 else 10 ** 6
d = D.decode(p, with_entities=False)
for e in d["events"]:
    if e[1] in ("stdout", "stdout_error") and e[3] == seat and r0 <= e[0] <= r1:
        for line in str(e[5]).splitlines():
            if pat.search(line):
                print("r%d %s" % (e[0], line[:240]))
