"""Where each team's spikes go by r200 (extract.py classes), per game means, non-oresund games.
Usage: python3 -I experiments/2026-11-29-top7-study/spike_split.py"""
import collections
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
by = collections.defaultdict(list)
for l in open(os.path.join(HERE, "sides.jsonl")):
    r = json.loads(l)
    if r["map"] != "oresund":
        by[r["team"]].append(r)
K = ("enemy_core", "on_enemy", "guard", "own_core", "other")
print("%-14s %4s " % ("team", "n") + " ".join("%10s" % k for k in K) + "   (spikes placed by r200 per game)")
for t, L in sorted(by.items()):
    print("%-14s %4d " % (t, len(L)) + " ".join("%10.1f" % (sum(r["spike_class_by200"].get(k, 0) for r in L) / len(L)) for k in K))
