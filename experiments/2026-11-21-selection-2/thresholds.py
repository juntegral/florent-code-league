#!/usr/bin/env python3
"""Binomial numbers behind the hit / miss thresholds of docs/selection-argument-2.md section 8, and the rule arithmetic of
sections 1 and 10. Baselines are the counts of calc.txt / gate_detail.txt / walk_excess.txt (line numbers in the document).
  python3 -I experiments/2026-11-21-selection-2/thresholds.py > experiments/2026-11-21-selection-2/thresholds.txt"""
from math import ceil, comb


def pmf(n, k, p):
    return comb(n, k) * p ** k * (1 - p) ** (n - k)


def le(n, k, p):
    return sum(pmf(n, i, p) for i in range(0, k + 1))


def ge(n, k, p):
    return sum(pmf(n, i, p) for i in range(k, n + 1))


print("== T1 ready -> PLACE/end >= 10 rounds. baseline v4d 71/92 = %.3f, v10 19/21 = %.3f" % (71 / 92, 19 / 21))
for p in (71 / 92, 19 / 21):
    print("   first six ready games, at most 2 with >= 10 rounds, if the rate stays %.3f: %.4f" % (p, le(6, 2, p)))
for p in (0.2, 0.3, 0.4):
    print("   at least 5 of six with >= 10 rounds if the true rate is %.1f: %.4f" % (p, ge(6, 5, p)))
print("== T2 titanium-only wait >= 10 rounds among games where only titanium was left. baseline v4d 34/57 = %.3f, v10 10/14 = %.3f" % (34 / 57, 10 / 14))
for p in (34 / 57, 10 / 14):
    print("   first six such games, at most 1 with >= 10, if the rate stays %.3f: %.4f" % (p, le(6, 1, p)))
for p in (0.1, 0.2):
    print("   at least 4 of six with >= 10 if the true rate is %.1f: %.4f" % (p, ge(6, 4, p)))
print("== T3 senja first-arrival excess <= 10 rounds. baseline v4d 4/30 = %.3f (never arrived counted as > 10), v10 0/6" % (4 / 30))
print("   first four senja games with a GO, at least 3 with excess <= 10, if the rate stays %.3f: %.4f" % (4 / 30, ge(4, 3, 4 / 30)))
for p in (0.6, 0.8):
    print("   at most 1 of four if the true rate is %.1f: %.4f" % (p, le(4, 1, p)))
print("== T4 pinned games ending with no departure and titanium >= 1000. baseline (Big O never-departed losses) v4d 7/10, v10 2/2")
print("   first four pinned games, at least 3 so, if the rate stays 0.7: %.4f ; at most 1 if it stays 0.7: %.4f" % (ge(4, 3, 0.7), le(4, 1, 0.7)))
print("== T5 siege games (>= 4 enemy sentinels within 10 rounds): our phase >= PLACE at the first. baseline 1/8")
print("   two of the first three such games, if the rate stays 0.125: %.4f" % ge(3, 2, 0.125))
print()
print("== rule arithmetic (doc: docs/florent-docs.md)")
core, sdmg, sreload, sammo = 500, 18, 2, 10
shots = ceil(core / sdmg)
print("   shots to destroy a core of %d at %d a shot: %d = %d ammo = %d voltium (2 ammo per voltium)" % (core, sdmg, shots, shots * sammo, shots * sammo // 2))
for n in (3, 4, 6, 8):
    print("   %d sentinels: %.1f damage a round, %.1f rounds for %d shots; with g healers (+4 each a round): g=3 -> %.1f rounds, g=5 -> %.1f rounds" % (
        n, n * sdmg / sreload, shots * sreload / n, shots, core / (n * sdmg / sreload - 12), core / (n * sdmg / sreload - 20)))
print("   healers that cancel one sentinel: %.2f (9 damage a round / 4 a heal)" % (sdmg / sreload / 4))
print("   to remove one sentinel (40 hp): gunner 7 a round -> %d shots = %d ammo; builder 2 a hit -> %d hits; spike 12 every 4 rounds -> %d strikes" % (
    ceil(40 / 7), ceil(40 / 7) * 4, 40 // 2, ceil(40 / 12)))
print("   lone builder placing min(guns, 4) = 4 sentinels: one build or one move a round (doc:990, R-ACT-01) -> at least 2 rounds a gun = 8 rounds;"
      " three builders in parallel: 4 guns in ceil(4/3) * 2 = 4 rounds; the most that waiting for the others can save: 4 rounds")
print("   spike on a builder: 12 every 4 rounds, builder hp 40 -> dies on strike %d, at most %d rounds after the spawn" % (ceil(40 / 12), ceil(40 / 12) * 4))
print("   one more builder: scale +0.20 -> need_ti + 1.1 * 4 * int-step of 30 * 0.2 = about %.1f" % (1.1 * 4 * 30 * 0.2))
print("   unhealed kill time by one attacking builder (2 a hit): conveyor 20 hp -> %d rounds, harvester 30 hp -> %d rounds" % (20 // 2, 30 // 2))
print("   passive income 2.5 a round: the longest wait for the PLACE gate with no entrance income and no spending: fire_ti 420 / 2.5 = %d rounds" % (420 / 2.5))
