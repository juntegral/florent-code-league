#!/usr/bin/env python3
"""Regroup calibration.md section 1 by first-catching stage, then by root cause (grouping chosen in docs/reasoning-depth.md).
Usage: python3 -I roots.py calibration.md"""
import re, sys, collections
rows = []
for line in open(sys.argv[1], encoding="utf-8"):
    m = re.match(r"\| ([SDLV]\d+) \|", line)
    if not m:
        continue
    c = [x.strip() for x in line.strip().strip("|").split("|")]
    rows.append({"id": c[0], "verdict": c[5], "kind": c[6], "stage": c[7]})
STAGES = ["말로 하는 반박", "반사실 실험", "눈으로 확인", "보류 시험"]
def first_stage(s):
    pos = [(s.find(k), k) for k in STAGES if s.find(k) >= 0]
    return min(pos)[1] if pos else None
by = collections.defaultdict(list)
for r in rows:
    if r["verdict"] in ("빗나감", "부분"):
        r["first"] = first_stage(r["stage"])
        by[r["first"]].append(r)
print("rows", len(rows), "verdicts", dict(collections.Counter(r["verdict"] for r in rows)))
for k in STAGES:
    print(k, len(by[k]), "miss", sum(r["verdict"] == "빗나감" for r in by[k]), "partial", sum(r["verdict"] == "부분" for r in by[k]),
          " ".join(r["id"] for r in by[k]))
# rows whose stage cell names a second stage as well
print("two stages named:", " ".join(r["id"] for k in STAGES for r in by[k] if sum(s in r["stage"] for s in STAGES) > 1))
# root-cause grouping (a judgement; rows that calibration.md ties to one cause are one root)
ROOTS = {
    "말로 하는 반박": [["S1", "S8", "S9", "S10", "S11", "S12", "S13", "S14"], ["L1"], ["L4"], ["V1"], ["V6"]],
    "반사실 실험": [["S2"], ["S3"], ["S5"], ["S15"], ["S16"], ["D1"], ["V10"], ["V12"]],
    "눈으로 확인": [["V2", "V3"], ["V4", "V5"]],
    "보류 시험": [["S7"], ["D2"], ["D4"]],
}
tot = 0
for k in STAGES:
    ids = sorted(x for g in ROOTS[k] for x in g)
    assert ids == sorted(r["id"] for r in by[k]), (k, ids, [r["id"] for r in by[k]])
    tot += len(ROOTS[k])
for k in STAGES:
    print("roots", k, len(ROOTS[k]), "of", tot, "= %.0f%%" % (100 * len(ROOTS[k]) / tot), "| rows", len(by[k]), "of 27 = %.0f%%" % (100 * len(by[k]) / 27))
fals_rows = len(by["반사실 실험"]) + len(by["보류 시험"]); fals_roots = len(ROOTS["반사실 실험"]) + len(ROOTS["보류 시험"])
print("falsification (counterfactual + held-out): rows %d of 27 = %.0f%%, roots %d of %d = %.0f%%" % (fals_rows, 100 * fals_rows / 27, fals_roots, tot, 100 * fals_roots / tot))
# verbal-refutation rows where calibration.md says the counter-evidence was already on record when the prediction was written
ON_RECORD = ["S1", "S8", "S9", "S10", "S11", "S12", "S13", "S14", "L4"]
print("verbal rows with counter-evidence already on record: %d of %d" % (len(ON_RECORD), len(by["말로 하는 반박"])))
