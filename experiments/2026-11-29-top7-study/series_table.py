"""Median and mean connected Ti harvesters every 10 rounds (r10..r200) per team (non-oresund games), and the share of games
with >= 1 connected Ti harvester at that round.
Usage: python3 -I experiments/2026-11-29-top7-study/series_table.py"""
import collections
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
by = collections.defaultdict(list)
for l in open(os.path.join(HERE, "sides.jsonl")):
    r = json.loads(l)
    if r["map"] != "oresund":
        by[r["team"]].append(r["conn_ti_series"])
R = list(range(10, 201, 10))
print("mean connected Ti harvesters")
print("%-14s" % "team" + "".join("%5d" % r for r in R))
for t, L in sorted(by.items()):
    print("%-14s" % t + "".join("%5.1f" % (sum(s[i] for s in L if len(s) > i) / max(1, sum(1 for s in L if len(s) > i))) for i in range(len(R))))
print("share of games with >= 1 connected Ti harvester (%)")
for t, L in sorted(by.items()):
    print("%-14s" % t + "".join("%5.0f" % (100.0 * sum(1 for s in L if len(s) > i and s[i] >= 1) / max(1, sum(1 for s in L if len(s) > i))) for i in range(len(R))))
