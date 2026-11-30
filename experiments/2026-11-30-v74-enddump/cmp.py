#!/usr/bin/env python3
"""Pairs each new/v74log game of rungames.py output with the same cur/v65log game (map, seed, seat, opponent) and prints
the winner of both, Ti, harvesters, end-dump builds, errors / Tracebacks / tled / max CPU of the new one.
  python3 -I experiments/2026-11-30-v74-enddump/cmp.py OT.jsonl"""
import json
import sys

rows = [json.loads(l) for l in open(sys.argv[1]) if l.startswith("{")]


def key(d):
    me = "A" if d["A"].endswith(("v74log", "v65log")) else "B"
    opp = d["B"] if me == "A" else d["A"]
    opp = "mirror" if opp in ("new/v74", "cur/v65") else opp.split("/")[-1]
    return d["map"], d["seed"], me, opp


new = {key(d): d for d in rows if "v74log" in d["A"] + d["B"]}
old = {key(d): d for d in rows if "v65log" in d["A"] + d["B"]}
same = diff = 0
bad = 0
for k in sorted(new):
    n, o = new[k], old.get(k)
    me = k[2]
    wn = "W" if n["winner"] == me else "L"
    wo = ("W" if o["winner"] == me else "L") if o else "?"
    builds = sum(1 for t in "AB" for x in n["marks"][t] if "end-dump" in x and "harvester" in x and t == me)
    e = sum(n["errors"].values()) + n["tracebacks"] + sum(v for v in n["tled"].values() if isinstance(v, int))
    bad += e
    if wn == wo:
        same += 1
    else:
        diff += 1
    print("%-10s s%s %s %-7s v74 %s %-18s v65 %s %-18s ti %s/%s harv %s v65harv %s dump %d err+tb+tled %d max %s" % (
        k[0], k[1], me, k[3], wn, n["cond"], wo, o["cond"] if o else "", n["tiA"], n["tiB"], n["harv"],
        o["harv"] if o else "", builds, e, n["max_us"]))
print("same winner %d, different %d, errors+tracebacks+tled %d" % (same, diff, bad))
