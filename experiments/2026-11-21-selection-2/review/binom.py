#!/usr/bin/env python3
"""P(at most 2 of six >= 10 rounds) and P(at least 5 of six) for the rates of check2.txt G/G2 (argument 8, result 1).
  python3 -I experiments/2026-11-21-selection-2/review/binom.py > experiments/2026-11-21-selection-2/review/binom.txt"""
import math


def le(k, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


for lab, p in (("G v4d all 46/92", 46 / 92), ("G v10 all 14/21", 14 / 21), ("G3a v4d all 12/92", 12 / 92),
               ("G3a v10 all 4/21", 4 / 21)):
    print("%-18s p %.3f | P(<= 2 of 6) %.3f | P(>= 5 of 6) %.3f" % (lab, p, le(2, 6, p), 1 - le(4, 6, p)))
