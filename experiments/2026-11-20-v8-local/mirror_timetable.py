#!/usr/bin/env python3
"""Against the deterministic v4d (not a gate): v8 (b_main, c_report.py) and v4d (b_v4d_1) in the same seat against
bots/v4d/c_report.py, combat maps, seed 1. GO, PLACE, FIRE, first sentinel, turns, winner. Same GO = the PREP path is
unchanged by the switch.
  python3 -I experiments/2026-11-20-v8-local/mirror_timetable.py > experiments/2026-11-20-v8-local/mirror_timetable.txt"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def load(f):
    out = {}
    for l in open(os.path.join(HERE, f + ".jsonl")):
        d = json.loads(l)
        for t, me, o in (("A", d["a"], d["b"]), ("B", d["b"], d["a"])):
            out[(me, o, d["map"], t)] = (d["lt"][t].get("sm", {}), d["res"]["turns"], d["res"]["winner"])
    return out


m = load("b_main")
v = load("b_v4d_1")
f = lambda x: "%4s/%4s/%4s/%4s turns %4s winner %s" % (x[0].get("go"), x[0].get("place"), x[0].get("fire"),
                                                       x[0].get("first_sentinel"), x[1], x[2])
sg = w8 = 0
print("map/seat    | v8: go/place/fire/1st sentinel | v4d: same")
for mp in ("senja", "fano", "dovre", "hallands", "tjorn", "heimaey", "lofoten", "samso"):
    for t in "AB":
        a = m[("bots/v8/c_report.py", "bots/v4d/c_report.py", mp, t)]
        b = v[("bots/v4d/c_report.py", "bots/v4d/c_report.py", mp, t)]
        sg += a[0].get("go") == b[0].get("go")
        w8 += a[2] == t
        print("%-9s %s | %s | %s" % (mp, t, f(a), f(b)))
print("same GO round %d/16; v8 won %d/16 against v4d (v4d against itself: 8/16 by symmetry of the pairing)" % (sg, w8))
