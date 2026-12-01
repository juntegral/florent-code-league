"""Summarize the v45 safety set: one line per game (winner seat, our result, turns, win condition), the error /
timeout line counts of stderr, the turret.rotate marks of our side. python3 -I summ.py S"""
import glob
import json
import os
import re
import sys

S = sys.argv[1]
bad = 0
for f in sorted(glob.glob(os.path.join(S, "g", "*-*-*.json"))):
    n = os.path.basename(f)[:-5]
    a, b, m = n.split("-")
    try:
        d = json.load(open(f))
    except Exception:
        print(n, "NOJSON")
        bad += 1
        continue
    err = open(f[:-5] + ".err", errors="replace").read()
    e = len(re.findall(r"Traceback|Error|timed out|TIMEOUT|exceeded", err))
    bad += e
    me = "A" if a == "v45" else "B"
    res = "W" if d["winner"] == me else ("L" if d["winner"] else "D")
    print("%-22s %s%d %-15s ti=%d/%d err=%d" % (n, res, d["turns"], d["win_condition"], d["a_titanium"], d["b_titanium"], e))
print("error/timeout lines:", bad)
