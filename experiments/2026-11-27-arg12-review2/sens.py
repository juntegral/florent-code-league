#!/usr/bin/env python3
"""arg12 second review: sensitivity of the pre-registered cost rule (12.2) on the committed mirror rows. Counts only.
 (a) decomposition of the 'spent' side: spike value (about 20 x scale per spike) versus the scale term (10/scale x raider spending);
 (b) cost-miss share if the scale term is dropped / halved (D2 delay model as predict.py);
 (c) binomial chance that the pooled share exceeds 1/2 at the n a server run can give (n scenes), for p = 0.43, 0.49, 0.61.
Usage: python3 -I experiments/2026-11-27-arg12-review2/sens.py > experiments/2026-11-27-arg12-review2/sens_log.txt"""
import ast
import json
import os
from math import comb

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FIX = os.path.join(ROOT, "experiments", "2026-11-27-arg12-fix")
rows = [json.loads(l) for l in open(os.path.join(FIX, "costfix_rows.jsonl"))]
raids = [r for r in rows if r["off"] and r["hit1"]]
D2 = [ast.literal_eval(l)["D2"] for l in open(os.path.join(FIX, "delay_log.txt")) if l.startswith("{")]
print("$ python3 -I experiments/2026-11-27-arg12-review2/sens.py")
print("raids %d, D2 model games %d" % (len(raids), len(D2)))


def med(v):
    v = sorted(v)
    return v[len(v) // 2]


# (a) spike value ~ 22 per spike (floor(20 x scale/100), scale about 105-125): lower/upper 20 and 25 per spike
for lo in (20, 25):
    sv = [lo * r["n"] for r in raids]
    sc = [r["spent"] - lo * r["n"] for r in raids]
    print("(a) spike value at %d/spike: median %.1f; scale term median %.1f; share of spent that is the scale term, median %.2f" % (
        lo, med(sv), med(sc), med([(r["spent"] - lo * r["n"]) / r["spent"] for r in raids])))


def exp_miss(frac_scale, sub, lo=22):
    tot = 0.0
    for r in sub:
        sp = lo * r["n"] + frac_scale * (r["spent"] - lo * r["n"])
        tot += sum(1 for d in D2 if sp + 2.5 * d > r["gainU"]) / float(len(D2))
    return tot


print("(b) expected cost-miss share with the D2 delay model, scale term x f (spike value fixed at 22/spike):")
for f in (1.0, 0.5, 0.0):
    print("    f=%.1f: %.1f / %d = %.2f" % (f, exp_miss(f, raids), len(raids), exp_miss(f, raids) / len(raids)))
print("    per opponent at f=1.0 / 0.5:")
for o in sorted(set(r["opp"] for r in raids)):
    sub = [r for r in raids if r["opp"] == o]
    print("      %-13s n=%2d  %.2f / %.2f" % (o, len(sub), exp_miss(1.0, sub) / len(sub), exp_miss(0.5, sub) / len(sub)))


def cdf(n, p, k):
    return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


print("(c) P(pass) = P(misses <= n/2) for n scene-games with a hit, true share p:")
for n in (10, 15, 20, 30):
    print("    n=%2d: " % n + "  ".join("p=%.2f %.2f" % (p, cdf(n, p, n // 2)) for p in (0.35, 0.43, 0.49, 0.60, 0.61)))
