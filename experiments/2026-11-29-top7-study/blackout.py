"""Economy blackouts: rounds r50..r400 (10-round samples) with 0 connected Ti harvesters. During them, what was the side's
Ti stock, and what did it build (kinds placed in the blackout samples' 10-round windows), and how many builders did it have.
Usage: python3 -I experiments/2026-11-29-top7-study/blackout.py   (non-oresund games; reads sides.jsonl + replays)"""
import collections
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import TOP7, US, blocked  # noqa: E402
import extract as X  # noqa: E402

idx = {"%s_%s" % (g["match_id"], g["game"]): g for g in (json.loads(l) for l in open(os.path.join(HERE, "games_index.jsonl")))}
sides = collections.defaultdict(dict)
for l in open(os.path.join(HERE, "sides.jsonl")):
    r = json.loads(l)
    if r["map"] != "oresund":
        sides[r["gid"]][r["seat"]] = r
stock = collections.defaultdict(list)
spent = collections.defaultdict(collections.Counter)
nrounds = collections.Counter()
bots = collections.defaultdict(list)
for gid, ss in sides.items():
    g = idx[gid]
    if blocked(g["match_id"], g["map"], [g["A"]["id"], g["B"]["id"]]):
        continue
    D = X.decode.decode(g["replay"], True)
    rd = D["rounds"]
    for t, r in ss.items():
        bo = [10 * (i + 1) for i, v in enumerate(r["conn_ti_series"]) if v == 0 and 10 * (i + 1) >= 50 and 10 * (i + 1) < len(rd)]
        if not bo:
            continue
        win = set()
        for b in bo:
            win.update(range(b - 9, b + 1))
        for b in bo:
            stock[r["team"]].append(rd[b][t]["titanium"])
            bots[r["team"]].append(rd[b][t]["kinds"].get("builder_bot", 0))
        nrounds[r["team"]] += len(win)
        for l in D["lifetimes"]:
            if l["team"] == t and l["born"] in win and l["kind"] != "core":
                spent[r["team"]][l["kind"]] += 1
print("%-14s %9s %10s %10s %10s  %s" % ("team", "bo_rounds", "stock_med", "stock>=100", "bots_med", "placed per 100 blackout rounds"))
for t in sorted(stock):
    S = stock[t]
    print("%-14s %9d %10s %9.0f%% %10s  %s" % (t, nrounds[t], statistics.median(S), 100.0 * sum(1 for x in S if x >= 100) / len(S),
                                             statistics.median(bots[t]),
                                             {k: round(100.0 * v / nrounds[t], 1) for k, v in spent[t].most_common(7)}))
