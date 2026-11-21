#!/usr/bin/env python3
"""Review check 8 of docs/selection-argument-3.md (independent reviewer): section 8's verdict lines use baselines pooled over
v11, v11d (the six dissect games), v10 and v4d (S3/thresholds3.txt:51-67). v12 is v11 SHIP plus switches (5, 11), so the
null for "the switch changed nothing" is v11's own rate. Counts are copied from the author's outputs (file:line below);
this script only recomputes the binomial tails at the v11 rate.

  B1 answered siege games       v11 8/13, v10 5/12, v4d 17/57, pooled 30/82   (S3/thresholds3.txt:52-56)
  B2 core kept in siege games   v11 4/15, v11d 2/2, v10 5/18, v4d 11/72, pooled 22/107 (S3/calc3c.txt:3, :32, :40, :54)
  B6 ring closed (>= 6 of 8)    v11 7/18, v11d 0/2, v10 10/18, v4d 50/80, pooled 67/118 (S3/calc3e.txt:64-67)
Verdict rules of section 8 (n = 6): B1 hit >= 5, miss <= 2; B2 hit >= 4, miss <= 1; B6 hit <= 1, miss >= 4.

  python3 -I experiments/2026-11-21-selection-3/review/rv8_thresholds.py > experiments/2026-11-21-selection-3/review/rv8_thresholds.txt
"""
from math import comb


def pmf(n, k, p):
    return comb(n, k) * p ** k * (1 - p) ** (n - k)


def ge(n, k, p):
    return sum(pmf(n, i, p) for i in range(k, n + 1))


def le(n, k, p):
    return sum(pmf(n, i, p) for i in range(0, k + 1))


ROWS = [
    ("B1 answered (hit >= 5 of 6, miss <= 2)", {"pooled": (30, 82), "v11": (8, 13), "v10": (5, 12), "v4d": (17, 57)}, "hi", 5, 2),
    ("B2 core kept (hit >= 4 of 6, miss <= 1)", {"pooled": (22, 107), "v11": (4, 15), "v11+v11d": (6, 17), "v10": (5, 18), "v4d": (11, 72)}, "hi", 4, 1),
    ("B6 ring closed (hit <= 1 of 6, miss >= 4)", {"pooled": (67, 118), "v11": (7, 18), "v11+v11d": (7, 20), "v10": (10, 18), "v4d": (50, 80)}, "lo", 1, 4),
]


def main():
    print(__doc__.split("\n\n")[0])
    for name, bases, side, hit, miss in ROWS:
        print("\n" + name)
        for tag, (k, n) in bases.items():
            p = k / n
            if side == "hi":
                ph, pm = ge(6, hit, p), le(6, miss, p)
            else:
                ph, pm = le(6, hit, p), ge(6, miss, p)
            print("  baseline %-9s %3d/%-3d = %.3f | P(hit verdict | no change) %.3f | P(miss verdict | no change) %.3f | P(neither) %.3f" % (
                tag, k, n, p, ph, pm, 1 - ph - pm))


if __name__ == "__main__":
    main()
