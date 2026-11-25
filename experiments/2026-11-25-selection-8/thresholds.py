#!/usr/bin/env python3
"""Sign-test boundaries of docs/selection-argument-8.md 6.3 (exact binomial, p = 1/2 under "no effect after the fire").

Among clean, correctly fired pairs with different outcomes (n discordant pairs), b = arm won and base lost.
  adopt boundary: smallest b with P(X >= b | n, 1/2) <= ALPHA_ADOPT, ALPHA_ADOPT = 0.0217 / 3
    (0.0217 = one-sided level of z 2.02, the last look of docs/ticket-method.md 2.1 item 4; split over the three arms so
    that the chance any arm passes with no effect stays at that level, 2.1 item 7)
  drop boundary (harm): smallest w = n - b with P(X >= w | n, 1/2) <= ALPHA_DROP = 0.05 (dropping is reversible: a
    switch can be built again, so a lower bar than adopting)
Also the chance to reach the adopt boundary when the true share of arm-better discordant pairs is q (0.7, 0.8, 0.9).
Standard library only."""
from math import comb

ALPHA_ADOPT = 0.0217 / 3
ALPHA_DROP = 0.05


def tail(n, k, p=0.5):
    return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def bound(n, a):
    for k in range(0, n + 1):
        if tail(n, k) <= a:
            return k
    return None


print("alpha_adopt %.5f alpha_drop %.2f" % (ALPHA_ADOPT, ALPHA_DROP))
print("n  adopt_b  drop_w  P(adopt|q=.7) P(adopt|q=.8) P(adopt|q=.9)")
for n in range(1, 36):
    a = bound(n, ALPHA_ADOPT)
    d = bound(n, ALPHA_DROP)
    pw = ["%.2f" % (tail(n, a, q) if a is not None else 0.0) for q in (0.7, 0.8, 0.9)]
    print("%-2d %-8s %-7s %s" % (n, a if a is not None else "-", d if d is not None else "-", "  ".join(pw)))
