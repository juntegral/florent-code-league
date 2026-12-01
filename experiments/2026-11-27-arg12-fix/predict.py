#!/usr/bin/env python3
"""arg12 fix 12.2 (e): the pre-registered prediction of the corrected cost rule. Joins the mirror raids (costfix_rows.jsonl: gain U,
spent without delay) with the delay model of our own raider (delay_log.txt: D2 per game, the 12.2 (d) rule) as an empirical
distribution: expected cost misses = sum over raids of P(2.5 x D2 > gain - spent). Model numbers, no verdict. Usage:
  python3 -I experiments/2026-11-27-arg12-fix/predict.py > experiments/2026-11-27-arg12-fix/predict_log.txt"""
import ast
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(os.path.join(HERE, "costfix_rows.jsonl"))]
raids = [r for r in rows if r["off"] and r["hit1"]]
DL = [ast.literal_eval(l) for l in open(os.path.join(HERE, "delay_log.txt")) if l.startswith("{")]
D2 = [x["D2"] for x in DL]
D1 = [x["D"] for x in DL]      # the literal reading: every round the CF worker holds a task
print("$ python3 -I experiments/2026-11-27-arg12-fix/predict.py")
print("mirror raids %d, delay model games %d (D2 sorted %s)" % (len(raids), len(D2), sorted(D2)))
for name, sub in [("ALL", raids)] + [(o, [r for r in raids if r["opp"] == o]) for o in sorted(set(r["opp"] for r in raids))]:
    exp = sum(sum(1 for d in D2 if r["spent"] + 2.5 * d > r["gainU"]) / float(len(D2)) for r in sub)
    d0 = sum(1 for r in sub if r["spent"] > r["gainU"])
    lit = sum(1 for r in sub if r["spent"] + 2.5 * r["walk"] > r["gainU"])
    e1 = sum(sum(1 for d in D1 if r["spent"] + 2.5 * d > r["gainU"]) / float(len(D1)) for r in sub)
    print("%-13s raids %2d | cost miss: delay 0 %2d (%.0f%%) | expected with D2 %.1f (%.0f%%) | whole walk (old term) %2d (%.0f%%)"
          " | literal D (task rounds) %.1f (%.0f%%)" % (
              name, len(sub), d0, 100.0 * d0 / len(sub), exp, 100.0 * exp / len(sub), lit, 100.0 * lit / len(sub), e1,
              100.0 * e1 / len(sub)))
