"""Same situation, different answer: after a connected Ti harvester count drops (10-round samples, r10..r400),
how fast does each team get back to the level before the drop?  Also: games where the side had 0 connected Ti
harvesters for 50+ rounds in r50..r400 (an economy blackout) and what share of those it still won.
Usage: python3 -I experiments/2026-11-29-top7-study/recovery.py [sides.jsonl]"""
import collections
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "sides.jsonl"))]
by = collections.defaultdict(list)
for r in rows:
    if r["map"] == "oresund":
        continue
    by[r["team"]].append(r)
print("%-14s %5s %6s %8s %9s %9s %10s %9s" % ("team", "games", "drops", "recov%", "rec_med", "rec<=30%", "blackout%", "bo_win"))
for team, L in sorted(by.items()):
    rec = [x for r in L for x in r["conn_recover"]]
    got = [x for x in rec if x is not None]
    bo = []
    for r in L:
        s = r["conn_ti_series"]  # r10..r400 step 10
        run, best = 0, 0
        for i, v in enumerate(s):
            if (i + 1) * 10 < 50:
                continue
            run = run + 1 if v == 0 else 0
            best = max(best, run)
        bo.append(best >= 5)
    nb = sum(bo)
    print("%-14s %5d %6d %7.0f%% %9s %8.0f%% %9.0f%% %9s" % (
        team, len(L), len(rec), 100.0 * len(got) / max(1, len(rec)), statistics.median(got) if got else "-",
        100.0 * sum(1 for x in got if x <= 30) / max(1, len(rec)), 100.0 * nb / len(L),
        "%d/%d" % (sum(1 for r, b in zip(L, bo) if b and r["won"]), nb)))
