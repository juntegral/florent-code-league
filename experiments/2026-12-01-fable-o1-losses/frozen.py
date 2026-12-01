#!/usr/bin/env python3
"""Do our first two builders move in the server games of one map? Per (version, seat): games, and how many steps our
first two builders took by r40 (0 = frozen).  python3 -I frozen.py REPLAYDIR MAP MINV"""
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

rep, mp, minv = sys.argv[1], sys.argv[2], int(sys.argv[3])
rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
seen = set()
agg = defaultdict(list)
for r in rows:
    v = r.get("version") or r.get("ver") or 0
    if r.get("map") != mp or v < minv or "match_id" not in r:
        continue
    k = (r["match_id"], r["game"])
    if k in seen:
        continue
    seen.add(k)
    p = os.path.join(rep, "%s_game_%d.replay26" % k)
    if not os.path.exists(p):
        continue
    d = D.decode(p, with_entities=True)
    us = r["seat"]
    bs = sorted([l for l in d["lifetimes"] if l["team"] == us and l["kind"] == "builder_bot"], key=lambda l: l["born"])[:2]
    mv = tuple(len([q for q in l.get("path", []) if q[0] <= 40]) for l in bs)
    agg[(v, us)].append((r.get("opp", "")[:8], "W" if r["result"] == 1 else "L", mv, r.get("tle")))
for k in sorted(agg):
    print("v%d %s" % k, " ".join("%s:%s%s" % (o, w, list(m)) for o, w, m, t in agg[k]))
