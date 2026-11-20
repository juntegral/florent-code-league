"""Which opponent gains most from +dp per game? Two readings (docs/ticket-method.md section 3).
abs  = change in P(Bo7 series)            -> matters for one match in isolation
log  = change in ln P(series)             -> matters for the title (product of series along the path)
Bo7 = first to 4. p values: v5 per-game rates, power/power.txt section J (pinned snapshots).
Run: python3 -I experiments/2026-11-21-ticket-method/synth/leverage.py
"""
from math import comb, log
def s(p):
    return sum(comb(3 + k, k) * p**4 * (1 - p)**k for k in range(4))
rates = [("Pantheon", 0.17), ("Flotte", 0.23), ("Lorem", 0.34), ("Big O", 0.49), ("5m", 0.83), ("Leviathan", 0.83)]
print("team       p     s(p)   s(p+.10)  abs gain  ln gain  ratio")
for t, p in rates:
    a, b = s(p), s(min(p + 0.10, 0.99))
    print("%-10s %.2f  %.3f  %.3f     %+.3f    %+.3f   x%.2f" % (t, p, a, b, b - a, log(b) - log(a), b / a))
print("p needed for series probability:")
for target in (0.5, 0.6, 0.7, 0.8, 0.9):
    lo, hi = 0.0, 1.0
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if s(m) < target else (lo, m)
    print("  s=%.1f -> p=%.3f" % (target, lo))
