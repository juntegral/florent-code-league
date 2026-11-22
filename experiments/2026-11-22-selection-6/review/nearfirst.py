#!/usr/bin/env python3
"""Review of docs/selection-argument-6.md 5.2: what the walk-to-the-first-known-candidate degenerates to. From scan6_games.jsonl
only (no replay opened). At d12 of D12PRE games: the design's first rule tile (replay truth, scan6.py rule: nearest to THEIR core)
against the nearest exposed cutting tile by our walk from our core (scan6.py near_exp: the tile a builder walking from home meets
first, if it knows only what it has walked past [model]). cut = their connected harvesters the spike cuts.
  python3 -I experiments/2026-11-22-selection-6/review/nearfirst.py > experiments/2026-11-22-selection-6/review/nearfirst.txt"""
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import tables6 as T  # noqa: E402
print("$ python3 -I experiments/2026-11-22-selection-6/review/nearfirst.py")
for pop in ("band", "top8"):
    ss = [r["samples"]["d12"] for r in T.R if r["pop"] == pop and T.trig(r, "D12PRE") and "d12" in r["samples"]]
    ss = [s for s in ss if s.get("conn", 0) >= 1]
    rf = [s for s in ss if s.get("rule")]
    ne = [s for s in ss if s.get("near_exp")]
    print("%s: D12PRE d12 samples with their conn >= 1: %d" % (pop, len(ss)))
    print("  rule first tile (n %d): d %s, walk from our core %s, harvesters cut %s, cuts all %d" % (
        len(rf), T.q3([s["rule"][0]["d"] for s in rf]), T.q3([s["rule"][0]["dc"] for s in rf]),
        T.q3([s["conn"] - s["rule"][0]["left"] for s in rf]), sum(1 for s in rf if s["rule"][0]["left"] == 0)))
    print("  nearest exposed tile (n %d): d %s, walk from our core %s, harvesters cut %s, cuts all %d, touches 1 line tile only %d" % (
        len(ne), T.q3([s["near_exp"]["d"] for s in ne]), T.q3([s["near_exp"]["dc"] for s in ne]),
        T.q3([s["near_exp"]["cut"] for s in ne]), sum(1 for s in ne if s["near_exp"]["cut"] >= s["conn"]), sum(1 for s in ne if s["near_exp"]["n"] == 1)))
print("EXIT lines: none")
