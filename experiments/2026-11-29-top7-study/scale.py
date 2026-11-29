"""Cost scale per team over time, recomputed from alive entities (doc:1395: conveyor/splitter/barrier/mine +1%,
harvester +5%, launcher/spike +10%, builder/gunner/sentinel +20%, removed again on destruction), with the share of each group.
Usage: python3 -I experiments/2026-11-29-top7-study/scale.py [games_index dir]
Assumption (unverified against the engine): every alive builder counts, including the first one."""
import collections
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import TOP7, US, blocked  # noqa: E402
import extract as X  # noqa: E402

GI = sys.argv[1] if len(sys.argv) > 1 else HERE
W = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10, "builder_bot": 20,
     "gunner": 20, "sentinel": 20}
GROUP = {"conveyor": "belt", "splitter": "belt", "barrier": "bar/mine", "mine": "bar/mine", "harvester": "harv",
         "launcher": "spike/lau", "spike": "spike/lau", "builder_bot": "bots", "gunner": "turret", "sentinel": "turret"}
res = collections.defaultdict(lambda: collections.defaultdict(list))
for g in (json.loads(l) for l in open(os.path.join(GI, "games_index.jsonl"))):
    if not g.get("replay") or blocked(g["match_id"], g["map"], [g["A"]["id"], g["B"]["id"]]) or g["map"] == "oresund":
        continue
    D = X.decode.decode(g["replay"], False)
    rd = D["rounds"]
    for t in "AB":
        if g[t]["id"] not in TOP7 and g[t]["id"] != US:
            continue
        name = TOP7.get(g[t]["id"], "us")
        for r in (50, 100, 200, 400):
            if r >= len(rd):
                continue
            k = rd[r][t]["kinds"]
            parts = collections.Counter()
            for kind, n in k.items():
                if kind in W:
                    parts[GROUP[kind]] += W[kind] * n
            res[name][r].append((sum(parts.values()), parts))
for name in sorted(res):
    line = []
    for r in (50, 100, 200, 400):
        L = res[name][r]
        if not L:
            continue
        tot = statistics.median([x[0] for x in L])
        shares = {gk: statistics.median([x[1].get(gk, 0) for x in L]) for gk in ("bots", "spike/lau", "harv", "belt", "bar/mine", "turret")}
        line.append("r%d +%d%% %s" % (r, tot, {k: v for k, v in shares.items() if v}))
    print("%-14s %s" % (name, " | ".join(line)))
