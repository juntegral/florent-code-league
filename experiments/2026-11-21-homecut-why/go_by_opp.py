#!/usr/bin/env python3
"""go_home.jsonl by opponent: first departure's class and the game result; and the games with no departure.
Usage: python3 -I experiments/2026-11-21-homecut-why/go_by_opp.py"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(os.path.join(HERE, "go_home.jsonl"))]
opps = sorted(set(x.get("opponent") for x in rows if x.get("opponent")))
meta = {}
import sys  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-20-replay-reading"))
import rr  # noqa: E402
for g in rr.band_games():
    meta[g["gid"]] = g
for opp in [o for o in [g["opponent"] for g in meta.values()] if o]:
    pass
seen = []
for g in meta.values():
    if g["opponent"] not in seen:
        seen.append(g["opponent"])
for opp in seen:
    R = [x for x in rows if meta[x["gid"]]["opponent"] == opp]
    cells = []
    for cls in ("INTACT", "PRESSED", "CUT"):
        T = [x for x in R if x["deps"] and x["deps"][0]["class"] == cls]
        cells.append("%s won %d/%d" % (cls, sum(1 for x in T if meta[x["gid"]]["won"]), len(T)))
    T = [x for x in R if not x["deps"]]
    cells.append("no departure won %d/%d" % (sum(1 for x in T if meta[x["gid"]]["won"]), len(T)))
    print("%-22s %s" % (opp, "; ".join(cells)))
