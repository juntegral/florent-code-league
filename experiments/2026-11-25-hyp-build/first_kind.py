#!/usr/bin/env python3
"""Scene check (experiments/2026-11-25-hyp-build): per team, the round each entity kind first appears and how many of it
were ever placed (tools/replay/branch.py state_rows).   python3 -I first_kind.py REPLAY TEAM KIND[,KIND...]"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import branch  # noqa: E402

rows, res = branch.state_rows(sys.argv[1])
team = sys.argv[2]
for kind in sys.argv[3].split(","):
    seen = {}
    for r, row in enumerate(rows):
        for i, s in row["ents"].items():
            if s[0] == kind and s[4] == team and i not in seen:
                seen[i] = r
    first = min(seen.values()) if seen else None
    print("%s team %s: placed %d, first at r%s; result %s" % (kind, team, len(seen), first,
                                                              {k: res[k] for k in ("winner", "win_condition", "turns")}))
