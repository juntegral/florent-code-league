#!/usr/bin/env python3
"""Is the v127 launcher tile free when it would be built? fano server games since v75 vs OPP on SEAT: any building (either
team) or a builder standing on (X, Y) at round R, and whether my builder N... (not traceable) - only the tile.
  python3 -I tilefree.py REPLAYDIR OPP SEAT X Y R"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

rep, opp, seat = sys.argv[1], sys.argv[2], sys.argv[3]
X, Y, R = int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
seen = set()
c = Counter()
for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl")):
    r = json.loads(l)
    if r.get("map") != "fano" or r.get("opp") != opp or r.get("seat") != seat or (r.get("version") or 0) < 75 \
            or "result" not in r or r["gid"] in seen:
        continue
    seen.add(r["gid"])
    p = os.path.join(rep, r["gid"] + ".replay26")
    if not os.path.exists(p):
        continue
    d = D.decode(p, with_entities=True)
    c["games"] += 1
    occ = []
    for lt in d["lifetimes"]:
        if lt["kind"] == "builder_bot":
            pos = [(lt["born"], lt["x"], lt["y"])] + [tuple(q) for q in lt.get("path", [])]
            cur = None
            for t, x, y in pos:
                if t <= R:
                    cur = (x, y)
            if cur == (X, Y) and (lt["died"] is None or lt["died"] > R):
                occ.append("builder " + lt["team"])
        elif (lt["x"], lt["y"]) == (X, Y) and lt["born"] <= R and (lt["died"] is None or lt["died"] > R):
            occ.append(lt["kind"] + " " + lt["team"])
    c["busy" if occ else "free"] += 1
    if occ:
        print(r["gid"][:8], occ)
print(dict(c))
