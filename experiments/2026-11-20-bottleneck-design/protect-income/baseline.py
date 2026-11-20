#!/usr/bin/env python3
"""Baseline numbers for the predictions of the design (from games.jsonl and keep.jsonl; v4d, five band passes).
near = core distance <= 20 (fano, tjorn, senja, heimaey); far = dovre, hallands.
Usage: python3 -I baseline.py"""
import json
import os
import statistics
from collections import Counter

H = os.path.dirname(os.path.abspath(__file__))
G = {(g["match_id"], g["game"]): g for g in map(json.loads, open(os.path.join(H, "games.jsonl")))}
K = [json.loads(x) for x in open(os.path.join(H, "keep.jsonl"))]
WEAK = ["Pantheon", "Big O", "The Flotte Experience", "Lorem Ipsum"]


def c(xs, t):
    return sum(1 for x in xs if x is not None and x <= t)


for name, sel in (("weak4 near", lambda k: k["opponent"] in WEAK and k["core_dist"] <= 20),
                  ("weak4 far", lambda k: k["opponent"] in WEAK and k["core_dist"] > 20),
                  ("strong near", lambda k: k["opponent"] not in WEAK and k["core_dist"] <= 20),
                  ("strong far", lambda k: k["opponent"] not in WEAK and k["core_dist"] > 20)):
    ks = [k for k in K if sel(k)]
    gs = [G[(k["match_id"], k["game"])] for k in ks]
    s60 = [g["stock60"] for g in gs]
    b140 = [k["vc_round"]["140"] for k in ks]
    cut = [k for k in ks if k["cut"]]
    d = sorted(k["cut"]["r"] - k["conn0"] for k in cut)
    print("%-11s n %3d | stock60 by r35 %2d, by r50 %2d, ever %2d | banked140 by r60 %2d, by r80 %2d, ever %2d | GO %2d PLACE %2d won %2d"
          % (name, len(ks), c(s60, 35), c(s60, 50), c(s60, 10 ** 6), c(b140, 60), c(b140, 80), c(b140, 10 ** 6),
             sum(1 for k in ks if k["go"] is not None), sum(1 for k in ks if k["place"] is not None), sum(k["won"] for k in ks)))
    print("            enemy cut before 200 banked: %2d games; rounds from first connection: within 8: %d, within 16: %d, within 24: %d; median %s; cause %s"
          % (len(cut), c(d, 8), c(d, 16), c(d, 24), statistics.median(d) if d else "-", dict(Counter(k["cut"]["cause"] for k in cut))))
    print("            Ti collected by r100 median %s | Ti stock r50 median %s r100 median %s | our Ti harvesters built by r50 median %s"
          % (statistics.median(g["tc"]["100"] for g in gs), statistics.median(g["ti"]["50"] for g in gs),
             statistics.median(g["ti"]["100"] for g in gs),
             statistics.median(sum(1 for h in g["harv"] if h["res"] == "ti" and h["born"] <= 50) for g in gs)))
ks = [k for k in K if k["opponent"] in WEAK]
print("weak4 all: banked<140 %d (won %d) | of them never connected %d, connected and cut %d, connected not cut %d" % (
    sum(1 for k in ks if k["vc_round"]["140"] is None), sum(k["won"] for k in ks if k["vc_round"]["140"] is None),
    sum(1 for k in ks if k["vc_round"]["140"] is None and k["conn0"] is None),
    sum(1 for k in ks if k["vc_round"]["140"] is None and k["conn0"] is not None and k["cut"]),
    sum(1 for k in ks if k["vc_round"]["140"] is None and k["conn0"] is not None and not k["cut"])))
a = [k for k in ks if k["vc_round"]["140"] is not None and k["place"] is None]
print("weak4 banked>=140 without PLACE: %d (GO %d); Ti stock at r100: %s" % (
    len(a), sum(1 for k in a if k["go"] is not None), sorted(G[(k["match_id"], k["game"])]["ti"]["100"] for k in a)))
# [model] a later first cut: near-map weak4 games that were cut with < 140 banked; 140 needs 24 rounds with two
# harvesters connected from the same round (stacks at build and every 4 rounds, R-HAR-02: 20 x 7 = 140 at t = 24)
xs = sorted(k["cut"]["r"] - k["conn0"] for k in ks if k["cut"] and k["vc_round"]["140"] is None and k["core_dist"] <= 20)
print("[model] near weak4 games cut with < 140 banked: %d; rounds connection->cut %s" % (len(xs), xs))
for delay in (0, 8, 12, 20):
    print("   [model] first cut later by %2d rounds: games with connection->cut >= 24: %d ; >= 36 (observed senja median 140 at connection + 36): %d"
          % (delay, sum(1 for x in xs if x + delay >= 24), sum(1 for x in xs if x + delay >= 36)))
# what our Ti harvesters returned: Ti collected by r50 / r100 per harvester built by then
for name, sel in (("weak4", lambda g: g["opponent"] in WEAK), ("strong", lambda g: g["opponent"] not in WEAK)):
    gs = [g for g in G.values() if sel(g)]
    print("%s: Ti harvesters built by r50, sum %d, Ti collected by r50 sum %d | built by r100 sum %d, Ti collected by r100 sum %d (games still running at r100: %d)" % (
        name, sum(sum(1 for h in g["harv"] if h["res"] == "ti" and h["born"] <= 50) for g in gs), sum(g["tc"]["50"] for g in gs),
        sum(sum(1 for h in g["harv"] if h["res"] == "ti" and h["born"] <= 100) for g in gs if g["N"] > 100),
        sum(g["tc"]["100"] for g in gs if g["N"] > 100), sum(1 for g in gs if g["N"] > 100)))
