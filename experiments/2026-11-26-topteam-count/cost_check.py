#!/usr/bin/env python3
"""cost_check: is the cost model (topteam_count.cost_model) right for a pulse rebuild? For pulsing sides (rebuild gap 0, age 1)
compare the modelled harvester cost with the observed spend of that round:
  observed = bal[r-1] + passive(r) + collected[r]-collected[r-1] - bal[r]   (passive = 10 per 4 rounds, R-PASS-01),
over rounds in which the side's only build is that harvester (one place event of the side that round). Uses 6 pulsing
sides of group a/b already counted in rows (first ones found). MODEL check only."""
import gzip
import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import topteam_count as T  # noqa: E402
from collections import Counter, defaultdict  # noqa: E402

n = 0
tot = Counter()
for g_ in "ab":
    for line in gzip.open(os.path.join(HERE, "rows_%s.jsonl.gz" % g_), "rt"):
        r = json.loads(line)
        if len(r["rebuilds"]) < 300 or n >= 6:
            continue
        sel = next(s for s in T.selections() if s["match_id"] == r["match_id"] and s["game"] == r["game"])
        for t in "AB":
            assert T.HOLD.why(sel["match_id"], sel["map"], sel["ids"][t]) is None
            T.G.refuse_holdout(sel["path"], sel["map"], sel["ids"][t])
        g = T.SC.Game(sel["path"])
        cost, spend = T.cost_model(g)
        S = r["side"]
        places = defaultdict(list)
        for e in g.ev:
            if e[1] == "place" and e[3] == S and e[4] != "core":
                places[e[0]].append((e[2], e[4]))
        rw = g.D["rounds"]
        diffs = Counter()
        for rb in r["rebuilds"][:400]:
            q = rb["reb"]
            if len(places[q]) != 1 or places[q][0][1] != "harvester" or q < 1:
                continue
            passive = 10 * (q // 4 - (q - 1) // 4)
            obs = rw[q - 1][S]["titanium"] + passive + rw[q][S]["titanium_collected"] - rw[q - 1][S]["titanium_collected"] - rw[q][S]["titanium"]
            mod = cost[places[q][0][0]]
            diffs[obs - mod] += 1
        print(r["match_id"][:8], r["game"], S, "map", r["map"], "rebuilds", len(r["rebuilds"]), "obs - model spend, count by value:", dict(diffs.most_common(5)))
        tot.update(diffs)
        n += 1
print("total", dict(tot.most_common(8)))
print("EXIT 0")
