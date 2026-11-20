#!/usr/bin/env python3
"""Event lines around the first ring swap and the core kill, for pinning rounds/tiles. Usage: python3 -I pins.py games.json swap.json OUT.txt"""
import json, sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode
G = {g["id"]: g for g in json.load(open(sys.argv[1]))["games"]}
S = {s["id"]: s for s in json.load(open(sys.argv[2]))}
out = open(sys.argv[3], "w")
for gid, g in G.items():
    s = S[gid]
    if not s["our_ring_removed"]: continue
    D = decode.decode(g["replay"])
    sw = s["our_ring_removed"][0]; x, y = sw["tile"]; r = sw["r"]
    us = g["us"]
    print("==", gid, "W" if g["won"] else "L", "us=" + us, "first ring swap tile", (x, y), "round", r, file=out)
    for e in D["events"]:
        if r - 12 <= e[0] <= r + 3 and ((e[1] in ("attack", "build_action") and (e[6], e[7]) == (x, y)) or (e[1] in ("place", "remove") and (e[5], e[6]) == (x, y))):
            print("  ", e, file=out)
out.close()
