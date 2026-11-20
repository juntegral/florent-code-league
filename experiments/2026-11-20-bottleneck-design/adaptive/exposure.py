#!/usr/bin/env python3
"""Which games would the switch rule touch? Rule S: the plan switches at the first round t <= TMAX at which a typed signal
is true (WALL2, SPIKE, BASH, or SIEGE with a core hit) while our strike is still in PREP (t < our GO round, or no GO).
Games not touched keep v4d's play up to the end (the switch is latched off at GO). Counts v4d's present outcome in the
touched and untouched games: touched wins = wins exposed to the change; touched losses = losses the change can address.
Usage: python3 -I exposure.py   (output starts at "[T16]")"""
import os, sys, statistics as S
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze2 as A
def first_sig(k):
    s = A.SG[k]
    c = [(s["WALL2"], "WALL"), (s["SPIKE"], "SPIKE"), (s["BASH"], "BASH")]
    if s["SIEGE"] is not None and s["HIT"] is not None:
        c.append((max(s["SIEGE"], s["HIT"]), "SIEGE"))
    c = [x for x in c if x[0] is not None]
    return min(c) if c else (None, None)
print("\n[T16] games touched by rule S, per opponent: touched / of them won, GO-later, PLACE | untouched / of them won")
for TMAX in (60, 100, 150):
    print("  TMAX = %d" % TMAX)
    tot = [0, 0, 0, 0]
    for o in A.opps:
        g = [k for k in A.war if A.ob[k]["opponent"] == o]
        t = [k for k in g if first_sig(k)[0] is not None and first_sig(k)[0] <= TMAX and (A.ob[k]["go"] is None or first_sig(k)[0] < A.ob[k]["go"])]
        u = [k for k in g if k not in t]
        cl = {}
        for k in t:
            cl[first_sig(k)[1]] = cl.get(first_sig(k)[1], 0) + 1
        print("    %-22s touched %2d (won %2d, GO %2d, PLACE %2d; median switch round %s; first class %s) | untouched %2d (won %2d)" % (
            o, len(t), sum(A.ob[k]["won"] for k in t), sum(A.ob[k]["go"] is not None for k in t), sum(A.ob[k]["place"] is not None for k in t),
            S.median([first_sig(k)[0] for k in t]) if t else "-", " ".join("%s %d" % kv for kv in sorted(cl.items())), len(u), sum(A.ob[k]["won"] for k in u)))
        tot[0] += len(t); tot[1] += sum(A.ob[k]["won"] for k in t); tot[2] += len(u); tot[3] += sum(A.ob[k]["won"] for k in u)
    print("    all: touched %d (won %d, lost %d) | untouched %d (won %d, lost %d)" % (tot[0], tot[1], tot[0] - tot[1], tot[2], tot[3], tot[2] - tot[3]))
