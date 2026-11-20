#!/usr/bin/env python3
"""Opportunity cost of switching away from v4d's plan, by cell = (signal state at round R) x (voltium distance class).
A cell where v4d's plan almost never reaches PLACE or wins is a cell where another plan costs nothing.
far = dovre, hallands (nearest voltium 20+ chain tiles, experiments/2026-11-20-band-anatomy/plan_volt_dist.txt).
Signal state at R: class by analyze2.classify (WALL2 > SPIKE > SIEGE+HIT > BASH > NONE), from what our units had seen.
Usage: python3 -I cells.py   (output starts at "[T14]")"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze2 as A
FAR = ("dovre", "hallands")
print("\n[T14] v4d outcome by cell: games / GO / PLACE / won / voltium ever >= 60")
for R in (40, 60, 80):
    print("  class at R = %d" % R)
    for far in (False, True):
        for cl in ("NONE", "WALL", "SPIKE", "SIEGE", "BASH", "any non-NONE"):
            g = [k for k in A.war if (A.ob[k]["map"] in FAR) == far and ((A.classify(k, R) == cl) or (cl == "any non-NONE" and A.classify(k, R) != "NONE"))]
            if not g:
                continue
            print("    %-4s %-13s games %3d GO %3d PLACE %3d won %3d v60 %3d | opponents: %s" % ("far" if far else "near", cl, len(g),
                  sum(A.ob[k]["go"] is not None for k in g), sum(A.ob[k]["place"] is not None for k in g), sum(A.ob[k]["won"] for k in g),
                  sum(A.dm[k]["volt"]["v60"] is not None for k in g),
                  " ".join("%s %d" % (o[:6], sum(1 for k in g if A.ob[k]["opponent"] == o)) for o in A.opps if any(A.ob[k]["opponent"] == o for k in g))))
print("\n[T15] the same with the extra condition 'our voltium_collected is still 0 at round R' (the core can read its own voltium and ammo)")
import json
obs = A.ob
for R in (40, 60, 80):
    print("  R = %d" % R)
    for far in (False, True):
        for non in (False, True):
            g = [k for k in A.war if (obs[k]["map"] in FAR) == far and (A.classify(k, R) != "NONE") == non
                 and obs[k]["eco"].get(str(R), {}).get("vc", 0) == 0 and str(R) in obs[k]["eco"]]
            print("    %-4s %-9s voltium 0 at R: games %3d GO %3d PLACE %3d won %3d | wins by opponent: %s" % ("far" if far else "near", "pressured" if non else "NONE", len(g),
                  sum(obs[k]["go"] is not None for k in g), sum(obs[k]["place"] is not None for k in g), sum(obs[k]["won"] for k in g),
                  " ".join("%s %d/%d" % (o[:6], sum(1 for k in g if obs[k]["opponent"] == o and obs[k]["won"]), sum(1 for k in g if obs[k]["opponent"] == o)) for o in A.opps if any(obs[k]["opponent"] == o for k in g))))
