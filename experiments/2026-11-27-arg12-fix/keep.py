#!/usr/bin/env python3
"""arg12 fix 12.6: move on or keep (heal) a placed raid spike? Mirror raids (costfix_rows.jsonl). Move on earns the next spike's
gain over the rounds between spikes; keeping earns at most the cut of the lines through the spike, 2.5 Ti a round per enemy Ti
harvester whose line passed the first spike's reach (R-HAR-02), and only in the rounds the enemy would otherwise have removed it.
Model numbers, no verdict. Usage: python3 -I experiments/2026-11-27-arg12-fix/keep.py > experiments/2026-11-27-arg12-fix/keep_log.txt"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(os.path.join(HERE, "costfix_rows.jsonl"))]
raids = [r for r in rows if r["off"] and r["hit1"]]


def med(v):
    v = sorted(v)
    return v[len(v) // 2] if v else None
gap = [b - a for r in raids for a, b in zip(r["bs"], r["bs"][1:])]
per = [r["gainU"] / r["n"] for r in raids]
multi = [r for r in raids if r["n"] >= 2]
print("$ python3 -I experiments/2026-11-27-arg12-fix/keep.py")
print("raids %d (with >= 2 spikes %d); spikes per raid median %s; rounds between consecutive spikes median %s (quartiles %s %s)" % (
    len(raids), len(multi), med([r["n"] for r in raids]), med(gap), sorted(gap)[len(gap) // 4], sorted(gap)[3 * len(gap) // 4]))
print("gain per spike (U) median %.1f -> move-on value per round median %.2f Ti" % (med(per), med(per) / max(1, med(gap))))
th = [r["through0"] for r in raids]
print("enemy(=victim) Ti harvesters whose line passed the first spike's reach: median %s, mean %.2f, share 0 %d/%d -> keep value per round <= 2.5 x that: median %.1f" % (
    med(th), sum(th) / float(len(th)), sum(1 for x in th if x == 0), len(th), 2.5 * med(th)))
