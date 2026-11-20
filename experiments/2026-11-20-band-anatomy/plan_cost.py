#!/usr/bin/env python3
"""plan.md 3절의 셈: 서버 거르기의 도전 수와 한도 시간, 승률 차의 SE, band 판만의 사격 고리 기준선.
전제: 20분에 도전 5개(docs/florent-docs.md:479, :497) -> 도전 하나에 한도 4분; 도전 하나는 맵 7개까지(ops/challenge.py MAX_MAPS);
band dd의 SE는 양쪽 2회씩에서 0.054(transfer.md 4-2), SE는 돌림 수의 제곱근으로 준다고 둔다[모형].
Usage: python3 -I experiments/2026-11-20-band-anatomy/plan_cost.py"""
import math
import os
import re

MIN_PER = 20 / 5
sets = {"band": 6, "band_holdout": 6, "band_b": 4}        # challenges per pass (one per team)


def cost(label, items):
    n = sum(sets[s] * k for s, k in items)
    print("%-44s %3d challenges  %4.0f min  %4.1f h" % (label, n, n * MIN_PER, n * MIN_PER / 60))
    return n


a = cost("baseline v4d: holdout x2, band_b x2, band x1", [("band_holdout", 2), ("band_b", 2), ("band", 1)])
b = cost("one candidate S1 (band x1)", [("band", 1)])
c = cost("one candidate S1+S2 (band x2)", [("band", 2)])
d = cost("three candidates through S2", [("band", 6)])
e = cost("stack verdict S3 (band x3, holdout x2, band_b x2)", [("band", 3), ("band_holdout", 2), ("band_b", 2)])
f = cost("extension to 10 band passes, both sides (+7 +7)", [("band", 14)])
print("total without extension: %d challenges, %.1f h; with: %d, %.1f h; daily cap %d" % (
    a + d + e, (a + d + e) * MIN_PER / 60, a + d + e + f, (a + d + e + f) * MIN_PER / 60, 24 * 60 // 20 * 5))
print()
for k in (2, 3, 5, 10):
    se = 0.054 * math.sqrt(2.0 / k)
    print("passes per side %2d: dd SE %.3f [model], 2 SE %.3f = %.1f wins of 84, 2.8 SE %.3f" % (k, se, 2 * se, 2 * se * 84, 2.8 * se))
print()
# band-only strike link baseline from plan_place_gate.txt (the eight band challenge matches of the four dissected teams)
BAND = ("1b38d886", "97632a10", "02428f79", "6f6b7407", "af1f6922", "a24c7065", "931dcfa9", "f45a4717")
go = placed = lean = 0
gaps = []
for line in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "plan_place_gate.txt"), encoding="utf-8"):
    m = re.search(r"\s(\w{8})_\d+_\w+\s+([WL]) go=(\d+) place=(\w+) .*lean_first=(\w+)", line)
    if not m or m.group(1) not in BAND:
        continue
    go += 1
    if m.group(4) != "None":
        placed += 1
        gaps.append(int(m.group(4)) - int(m.group(3)))
    elif m.group(5) != "None":
        lean += 1
print("band games of the four teams that reached GO: %d, placed %d, never placed %d (lean condition held in %d); go->place gaps %s" % (
    go, placed, go - placed, lean, sorted(gaps)))
