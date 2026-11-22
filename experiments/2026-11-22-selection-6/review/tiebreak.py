#!/usr/bin/env python3
"""Review of docs/selection-argument-6.md M-d / R10 ("a raid alone cannot win"): the first tiebreak is titanium collected
(R-TIE-01, doc:813). In band trigger games (botlike.py variant C, same filters, cached series only) lost by the tiebreak:
their titanium collected at the trigger round against ours at the end. If theirs at the trigger is already above our final
value, no raid can win that game on the tiebreak; if below, a raid that stops their deliveries from then on would win it
[upper bound: it assumes their inflow goes to 0 at once and stays there].
  python3 -I experiments/2026-11-22-selection-6/review/tiebreak.py > experiments/2026-11-22-selection-6/review/tiebreak.txt"""
import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
S6 = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(S6, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-22-selection-5"))
import scan5  # noqa: E402
SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
VERDICT = {"lofoten", "samso", "inari"}
print("$ python3 -I experiments/2026-11-22-selection-6/review/tiebreak.py")
H, games = scan5.game_list()
R = [json.loads(l) for l in open(os.path.join(S6, "scan6_games.jsonl"))]
res = {}
for row in R:
    if row["pop"] != "band" or row["map"] in SEALED or row["map"] in VERDICT or row["won"] or row["t0"] is None:
        continue
    g = next(x for x in games if x["gid"] == row["gid"] and x["pop"] == "band")
    if scan5.refuse(H, g):
        continue
    p = os.path.join(scan5.rr.CACHE, row["gid"] + ".json")
    if not os.path.isfile(p):
        continue
    rows = json.load(open(p))["rows"]
    N = len(rows)
    deliv = [0] + [1 if rows[r]["us"]["res"] > rows[r - 1]["us"]["res"] else 0 for r in range(1, N)]
    bdry = [all(deliv[q] == 0 for q in range(max(0, r - 3), r + 1)) for r in range(N)]
    core = [o["us"]["core"] for o in rows]
    t = None
    for r in range(row["t0"] + 11, N):
        if all(bdry[q] for q in range(r - 11, r + 1)) and rows[r]["phase"] == 0 and not (r >= 20 and core[r] < core[r - 20]):
            t = r
            break
    if t is None:
        continue
    us_end = rows[-1]["us"]["ti_coll"]
    them_t = rows[t]["them"]["ti_coll"]
    them_end = rows[-1]["them"]["ti_coll"]
    k = (row["opp"][:10], row["wc"])
    res.setdefault(k, []).append((them_t < us_end, us_end, them_t, them_end, rows[t]["us"]["ti_coll"]))
for k, v in sorted(res.items()):
    print("%-10s %-20s n %2d | theirs at trigger < ours at end (a raid could win the tiebreak) %2d | ours at trigger %s | theirs at trigger %s | theirs at end %s" % (
        k[0], k[1], len(v), sum(1 for x in v if x[0]), sorted(x[4] for x in v), sorted(x[2] for x in v), sorted(x[3] for x in v)))
print("EXIT lines: none")
