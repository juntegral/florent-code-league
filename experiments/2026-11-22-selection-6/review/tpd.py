#!/usr/bin/env python3
"""Review of docs/selection-argument-6.md P15-P19: the third-party raid spikes of teams6_rows.jsonl split by d (Chebyshev
distance to the TARGET's core block). No replay is opened; rows are the author's (teams6.py docstring for the fields).
Selection = P15's row "raider not us, no cover, d3+" (teams6_tables.txt:245) and the top8 targets as there.
  python3 -I experiments/2026-11-22-selection-6/review/tpd.py > experiments/2026-11-22-selection-6/review/tpd.txt"""
import json
import os
HERE = os.path.dirname(os.path.abspath(__file__))
S6 = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(S6, "..", ".."))
rows = [json.loads(l) for l in open(os.path.join(S6, "teams6_rows.jsonl"))]
L = json.load(open(os.path.join(ROOT, "loop", "ladder", "20261121T233325Z-ladder.json")))["teams"]
top = set(x["team_id"] for x in L if x["rank"] <= 8)
sel = [r for r in rows if r["team_id"] in top and r["raider"] != "meowsaurus" and not r["cover"] and r["d"] >= 3]
print("$ python3 -I experiments/2026-11-22-selection-6/review/tpd.py")
print("rows %d, selected (top8 target, raider not us, no cover, d >= 3) %d" % (len(rows), len(sel)))
bins = [(3, 4), (5, 6), (7, 9), (10, 14), (15, 99)]
for lo, hi in bins:
    b = [r for r in sel if lo <= r["d"] <= hi]
    n = len(b)
    if not n:
        continue
    gone16 = sum(1 for r in b if r["life"] is not None and r["life"] <= 16)
    stood = sum(1 for r in b if r["life"] is None)
    cb = [r for r in b if r["c0"] and r["c0"] > 0]
    cut = sum(1 for r in cb if r["cmin"] < r["c0"])
    zero = sum(1 for r in cb if r["cmin"] == 0)
    tsp = sum(1 for r in b if r["cause"] == "tspike")
    print("d %2d-%-2d n %4d (%3.0f%%) | gone <= 16: %4d | stood to end: %4d | removed by a spike of the target: %4d | conn > 0 before %4d: cut %4d (%.0f%%), to 0 %3d" % (
        lo, hi, n, 100.0 * n / len(sel), gone16, stood, tsp, len(cb), cut, 100.0 * cut / max(1, len(cb)), zero))
for cov in (False, True):
    b = [r for r in rows if r["team_id"] in top and r["raider"] != "meowsaurus" and r["cover"] == cov and r["d"] == 2]
    cb = [r for r in b if r["c0"] and r["c0"] > 0]
    print("d 2 (outside P15's selection), under cover %-5s n %4d | gone <= 16: %4d | stood to end: %4d | conn > 0 before %4d: cut %4d" % (
        cov, len(b), sum(1 for r in b if r["life"] is not None and r["life"] <= 16), sum(1 for r in b if r["life"] is None), len(cb),
        sum(1 for r in cb if r["cmin"] < r["c0"])))
print("EXIT lines: none")
