"""Defender view of siege.jsonl: siege spikes placed AGAINST each team, how long they lived, how they died, and the defender's Ti.
Usage: python3 -I experiments/2026-11-29-top7-study/siege_defense.py [siege.jsonl]"""
import collections
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "siege.jsonl"))]
by = collections.defaultdict(list)
for r in rows:
    if r["n"] >= 3:
        by[r["opp"]].append(r)
print("%-14s %5s %9s %9s %9s  %s" % ("defender", "games", "life_med", "defTiEnd", "atkTiEnd", "how the siege spikes died (sum)"))
for d, L in sorted(by.items(), key=lambda kv: -len(kv[1])):
    if len(L) < 5:
        continue
    death = collections.Counter()
    for r in L:
        death.update(r.get("spike_death", {}))
    tot = sum(death.values())
    print("%-14s %5d %9s %9s %9s  %s" % (d, len(L), statistics.median([r["life_med"] for r in L]),
                                         statistics.median([r["opp_ti_end"] for r in L]), statistics.median([r["own_ti_end"] for r in L]),
                                         {k: "%d%%" % (100 * v / tot) for k, v in death.most_common()}))
