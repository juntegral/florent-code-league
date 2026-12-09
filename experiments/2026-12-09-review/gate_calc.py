# Gate calculations for SCAFFOLD-NOTES.md section 11 (3000 games, two-sided 95%, threshold 0.5 + 0.98/sqrt(3000)).
# (1) pass probability by true effect d (same formula as SCAFFOLD-NOTES.md:170) -> hitchhiking: a null A paired with B passes at B's rate.
# (2) one reading of "남은 판은 잡음 구간에": a null result in the noise band gets 3000 more games, re-tested at the pooled 6000.
from math import sqrt, erf, exp, pi
P = lambda z: .5 * (1 + erf(z / sqrt(2)))
phi = lambda z: exp(-z * z / 2) / sqrt(2 * pi)
b = .5 + .98 / sqrt(3000)
for d in (-.01, 0, .01, .015, .02, .03):
    print("true effect %+.3f pass %.3f" % (d, 1 - P((b - .5 - d) / sqrt((.5 + d) * (.5 - d) / 3000))))
s, n, lo, hi = 0.0, 20000, -1.96, 1.96
h = (hi - lo) / n
for i in range(n):
    z1 = lo + (i + .5) * h
    s += phi(z1) * (1 - P(1.96 * sqrt(2) - z1)) * h
print("null: stage-1 pass %.4f, continuation adds %.4f, total %.4f" % (1 - P(1.96), s, 1 - P(1.96) + s))
