#!/usr/bin/env python3
"""Decode every replay in a folder (tools/replay/decode.py, read only) and list the SW marker lines found in the "stdout"
events: per game the count per (team, switch) and the lines themselves.
  python3 -I capture.py REPLAY_DIR"""
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402

for rp in sorted(glob.glob(os.path.join(sys.argv[1], "*.replay26"))):
    out = decode.decode(rp, with_entities=True)
    ev = [e for e in out["events"] if e[1] == "stdout"]
    lines = []
    for e in ev:
        for ln in e[5].splitlines():
            if ln.startswith("SW "):
                lines.append((e[3], ln))
    cnt = {}
    for team, ln in lines:
        k = (team, ln.split()[1])
        cnt[k] = cnt.get(k, 0) + 1
    print("== %s" % os.path.basename(rp))
    print("stdout events %d (decoder cap 200), SW lines %d" % (len(ev), len(lines)))
    for k, v in sorted(cnt.items()):
        print("  team %s %-14s %d" % (k[0], k[1], v))
    for team, ln in lines:
        print("  [%s] %s" % (team, ln))
