"""band tails and the n6 per-opponent base check (numbers from experiments/2026-11-27-arg13-fix/fix13_log.txt B-section tables)."""
from math import comb
def cdf(n, p, b): return sum(comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(b))
print("K1 any1 band 49: P(X<49 | 60, 27/30) = %.4f" % cdf(60, .9, 49))
print("K2 any1 band 11: P(X<11 | 60, 18/60) = %.4f" % cdf(60, .3, 11))
# n6 base per opponent, any1: (n6, scenes on an entry with approach form)
b = 6 / 19; thr = b + .25
print("pooled b %.3f thr %.3f" % (b, thr))
for o, (n6, sc) in {"EMPEROR": (1, 4), "Pantheon": (0, 6), "Torsko": (3, 4), "Cookie": (0, 0), "Erebus": (2, 5)}.items():
    fires = n6 >= 2 and sc and n6 / sc > thr
    pt = sum(comb(sc, k) * b ** k * (1 - b) ** (sc - k) for k in range(n6, sc + 1)) if sc else None
    print(o, n6, sc, "share %.2f" % (n6 / sc) if sc else "-", "n6-void on base alone:", bool(fires), "P(X>=n6|pooled b) = %s" % (None if pt is None else round(pt, 3)))
bf = 3 / 7; thf = bf + .25
print("fixed: b %.3f thr %.3f; Torsko 2/2 -> %s" % (bf, thf, 2 / 2 > thf))
