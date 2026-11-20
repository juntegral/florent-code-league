#!/usr/bin/env python3
"""v4d baselines for the pre-registered predictions (band, version 5, combat games). Usage: python3 -I baselines.py (output from "[T17]")"""
import os, sys, statistics as S
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze2 as A
import exposure as E
ob, dm = A.ob, A.dm
print("\n[T17] baselines")
for o in A.opps:
    g = [k for k in A.war if ob[k]["opponent"] == o]
    ring = [sum(1 for x in ob[k]["ent"]["barrier"] if x[2] <= 1 and x[0] <= 100 and (x[4] is None or x[4] > 100)) for k in g if ob[k]["turns"] > 100]
    print("  %-22s enemy barriers standing on our core ring (Chebyshev 1) at r100: median %g, games with >= 6: %d of %d" % (o, S.median(ring) if ring else 0, sum(1 for x in ring if x >= 6), len(ring)))
weak = ("Big O", "Lorem Ipsum", "Pantheon", "The Flotte Experience")
def touched(k, T=60):
    t = E.first_sig(k)[0]
    return t is not None and t <= T and (ob[k]["go"] is None or t < ob[k]["go"])
tw = [k for k in A.war if ob[k]["opponent"] in weak and touched(k)]
print("  weak four, touched (TMAX 60): games %d, voltium>=60 %d, voltium>=140 %d, GO %d, PLACE %d, won %d" % (len(tw), sum(dm[k]["volt"]["v60"] is not None for k in tw),
      sum(dm[k]["volt"]["v140"] is not None for k in tw), sum(ob[k]["go"] is not None for k in tw), sum(ob[k]["place"] is not None for k in tw), sum(ob[k]["won"] for k in tw)))
cell = [k for k in A.war if A.classify(k, 60) != "NONE" and ob[k]["eco"].get("60", {}).get("vc", 1) == 0]
print("  dead-plan cell (class != NONE at r60 and voltium_collected 0 at r60): games %d, voltium>=60 ever %d, GO %d, PLACE %d, won %d; per opponent %s" % (
    len(cell), sum(dm[k]["volt"]["v60"] is not None for k in cell), sum(ob[k]["go"] is not None for k in cell), sum(ob[k]["place"] is not None for k in cell),
    sum(ob[k]["won"] for k in cell), " ".join("%s %d" % (o[:6], sum(1 for k in cell if ob[k]["opponent"] == o)) for o in A.opps)))
allw = [k for k in A.war if ob[k]["opponent"] in weak]
prot = [k for k in A.war if ob[k]["opponent"] not in weak]
print("  weak four all: games %d won %d GO %d PLACE %d | protected two: games %d won %d GO %d PLACE %d, touched %d (won %d)" % (
    len(allw), sum(ob[k]["won"] for k in allw), sum(ob[k]["go"] is not None for k in allw), sum(ob[k]["place"] is not None for k in allw),
    len(prot), sum(ob[k]["won"] for k in prot), sum(ob[k]["go"] is not None for k in prot), sum(ob[k]["place"] is not None for k in prot),
    sum(1 for k in prot if touched(k)), sum(ob[k]["won"] for k in prot if touched(k))))
import json
b = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "budget.json")))
ti = [x["ti"] for key, v in b.items() if key.split("|")[1] in ("WALL2", "SPIKE", "BASH") and key.split("|")[0] in weak for x in v]
ti60 = [x["ti60"] for key, v in b.items() if key.split("|")[1] in ("WALL2", "SPIKE", "BASH") and key.split("|")[0] in weak for x in v]
print("  weak four, titanium in hand at a typed signal: median %g (n %d signal-games), p25 %g; 60 rounds later median %g, p25 %g" % (
    S.median(ti), len(ti), sorted(ti)[len(ti) // 4], S.median(ti60), sorted(ti60)[len(ti60) // 4]))
print("  [model] need_ti for 4 sentinels (bots/v4d/strike.py:10-20) at scale 2.0: %.0f, 2.4: %.0f" % tuple(1.1 * sum(int(30 * (s + 0.2 * k)) for k in range(4)) for s in (2.0, 2.4)))
