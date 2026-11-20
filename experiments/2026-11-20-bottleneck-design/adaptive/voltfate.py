#!/usr/bin/env python3
"""Per game with a truth label and voltium never reaching 60: did voltium ever flow, when did it stop, and which signal
came first. Also: our voltium harvesters ever built (decode place events on voltium ore). Usage: python3 -I voltfate.py"""
import os, sys, statistics as S
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze3 as T
A = T.A
import observe as O
print("\n[T13] games with a truth label where voltium_collected never reached 60, by map distance class")
NEAR = ("senja", "fano", "tjorn", "heimaey")       # nearest voltium <= 8 chain tiles (band-anatomy plan_volt_dist.txt)
rows = []
for k in A.war:
    if not T.TR[k] or A.dm[k]["volt"]["v60"] is not None:
        continue
    r = A.ob[k]
    path = os.path.join(O.SCRATCH, "%s_game_%s.replay26" % k)
    if O.refused(path, r["map"], None):
        continue
    D = O.decode.decode(path)
    us = r["seat"]
    hdr = D["header"]["rows"]
    vh = [e for e in D["events"] if e[1] == "place" and e[3] == us and e[4] == "harvester" and hdr[e[6]][e[5]] == "4"]
    vh_lost = [e for e in D["events"] if e[1] == "remove" and e[3] == us and e[4] == "harvester" and hdr[e[6]][e[5]] == "4"]
    rows.append({"k": k, "opp": r["opponent"], "map": r["map"], "near": r["map"] in NEAR, "vfirst": A.dm[k]["volt"]["first"],
                 "vlast": A.dm[k]["volt"]["last_rise"], "vend": A.dm[k]["volt"]["end"], "vh_first": vh[0][0] if vh else None,
                 "vh_n": len(vh), "vh_lost": len(vh_lost), "labels": sorted(T.TR[k]),
                 "sig": min([x for x in (A.SG[k]["WALL2"], A.SG[k]["SPIKE"], A.SG[k]["BASH"], A.SG[k]["HIT"]) if x is not None], default=None)})
def cnt(g, f):
    return sum(1 for x in g if f(x))
for near in (True, False):
    g = [x for x in rows if x["near"] == near]
    print("  %s voltium maps: games %d | no voltium harvester ever built %d | harvester built but voltium_collected 0 %d | some voltium then stopped %d" % (
        "near" if near else "far ", len(g), cnt(g, lambda x: x["vh_n"] == 0), cnt(g, lambda x: x["vh_n"] > 0 and x["vend"] == 0),
        cnt(g, lambda x: x["vend"] > 0)))
    print("      first signal before the first voltium harvester (or none built): %d | voltium harvesters built total %d, destroyed total %d" % (
        cnt(g, lambda x: x["sig"] is not None and (x["vh_first"] is None or x["sig"] < x["vh_first"])), sum(x["vh_n"] for x in g), sum(x["vh_lost"] for x in g)))
    for o in sorted(set(x["opp"] for x in g)):
        h = [x for x in g if x["opp"] == o]
        print("      %-22s games %2d | no V harvester %2d | built, 0 collected %2d | some then stopped %2d | median first V harvester %s, first signal %s" % (
            o, len(h), cnt(h, lambda x: x["vh_n"] == 0), cnt(h, lambda x: x["vh_n"] > 0 and x["vend"] == 0), cnt(h, lambda x: x["vend"] > 0),
            S.median([x["vh_first"] for x in h if x["vh_first"] is not None]) if any(x["vh_first"] is not None for x in h) else "-",
            S.median([x["sig"] for x in h if x["sig"] is not None]) if any(x["sig"] is not None for x in h) else "-"))
