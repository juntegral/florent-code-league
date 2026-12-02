#!/usr/bin/env python3
"""Drop held-out games (tools/replay/holdout.py) from a pattern.py output in place (the first full run predates the
filter in pattern.py).  python3 -I dropheld.py pattern_all.jsonl"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from holdout import Holdout  # noqa: E402

h = Holdout()
rows = {}
for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl")):
    d = json.loads(l)
    rows[d["gid"]] = d
out = []
drop = set()
for l in open(sys.argv[1]):
    d = json.loads(l)
    r = rows[d["gid"]]
    if (r.get("opp_id"), r.get("map")) in h.pairs or r.get("match_id") in h.matches or r.get("map") in h.sealed:
        drop.add(d["gid"])
        continue
    out.append(l)
open(sys.argv[1], "w").writelines(out)
print("dropped held-out games", len(drop), "kept lines", len(out))
