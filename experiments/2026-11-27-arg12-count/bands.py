#!/usr/bin/env python3
"""arg12: fire bands (켜짐 띠) of the components. The share p is counted here from rows.jsonl.gz (games not on oresund; oresund has no
offensive spike for anyone, topteam-count A12), per base: v20 games (base26 = v20) and v27 games (base26 + P5 + M1 + M2), and all.
The band for n games is the smallest k with P(X <= k - 1) <= 0.025 < P(X <= k) for X ~ Bin(n, p) (the form of argument 11 13.6):
fewer than k firing games means "look for a build defect first".
  C1: the naming proxy holds by r150 (count.py name_proxy).
  C2: a rule-ready round of a builder of ours by r300 (count.py rule_ready).
  C3: a launcher-adjacent round of a builder of ours, whole game (count.py launch_adj).
Usage: python3 -I experiments/2026-11-27-arg12-count/bands.py > experiments/2026-11-27-arg12-count/bands_log.txt"""
import gzip, json, os
from math import comb
HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in gzip.open(os.path.join(HERE, "rows.jsonl.gz"), "rt")]
rows = [r for r in rows if r["map"] != "oresund"]


def lower(n, p, a=0.025):
    cum = 0.0
    for k in range(n + 1):
        cum += comb(n, k) * p ** k * (1 - p) ** (n - k)
        if cum > a:
            return k
    return n


TESTS = {"C1": lambda r: r["name_proxy"] is not None,
         "C2": lambda r: any(b["rule_ready"]["300"] for b in r["bots"]),
         "C3": lambda r: any(b["launch_adj"]["1000"] for b in r["bots"])}
print("$ python3 -I experiments/2026-11-27-arg12-count/bands.py")
for base, f in (("v20", lambda r: r["version"] == 20), ("v27", lambda r: r["version"] == 27), ("all", lambda r: True)):
    rs = [r for r in rows if f(r)]
    for c, t in TESTS.items():
        k = sum(1 for r in rs if t(r))
        p = k / len(rs)
        print("%s base %-3s: %d/%d = %.3f | band for 60 games (10 tickets, not oresund) X >= %d | for 30 games (pinned five) X >= %d"
              % (c, base, k, len(rs), p, lower(60, p), lower(30, p)))
