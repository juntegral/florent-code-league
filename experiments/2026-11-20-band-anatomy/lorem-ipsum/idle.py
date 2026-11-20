#!/usr/bin/env python3
"""Our builders after the economy stalls: titanium in the bank, build actions, moves and distinct tiles visited by
our builders from round 100 to the end, and our builder count. Usage: python3 -I idle.py games.json OUT.json"""
import json, sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode
G = json.load(open(sys.argv[1]))["games"]
res = []
for g in G:
    D = decode.decode(g["replay"], True); R = D["rounds"]; T = len(R); us = g["us"]; ev = D["events"]
    S = 100
    if T <= S: continue
    ob = [l for l in D["lifetimes"] if l["team"] == us and l["kind"] == "builder_bot"]
    moves = sum(1 for l in ob for p in l.get("path", []) if p[0] >= S)
    tiles = len({(p[1], p[2]) for l in ob for p in l.get("path", []) if p[0] >= S})
    builds = sum(1 for e in ev if e[1] == "build_action" and e[3] == us and e[0] >= S)
    places = {}
    for e in ev:
        if e[1] == "place" and e[3] == us and e[0] >= S: places[e[4]] = places.get(e[4], 0) + 1
    ti = {r: R[r][us]["titanium"] for r in (100, 200, 300, 500, 999) if r < T}
    bots = {r: R[r][us]["kinds"].get("builder_bot", 0) for r in (100, 200, 300, 500, 999) if r < T}
    row = {"id": g["id"], "W": g["won"], "T": T, "rounds_from_100": T - S, "builder_moves": moves, "distinct_tiles": tiles,
           "build_actions": builds, "placed": places, "titanium": ti, "builders": bots}
    res.append(row); print(json.dumps(row))
json.dump(res, open(sys.argv[2], "w"), indent=1)
