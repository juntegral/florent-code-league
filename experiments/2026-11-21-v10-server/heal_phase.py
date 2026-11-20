#!/usr/bin/env python3
"""line.heal by our strike phase at the first hit (exchange.py field "phase": 0 PREP, >= 1 GO or later = the squad is away),
per opponent, over the reachable, sensed k=1 HIT episodes of v10's server games (episodes_v10.jsonl; calc.py's
definitions) and of the version-5 baseline (experiments/2026-11-21-homecut-why/episodes.jsonl). Counted after the
deep reads, to explain why the first six games (all Flotte) healed less; not used for any threshold.
  python3 -I experiments/2026-11-21-v10-server/heal_phase.py > heal_phase.txt"""
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from stand_check import reach, sensed  # noqa: E402

for name, p in (("v10", os.path.join(HERE, "episodes_v10.jsonl")),
                ("v4d", os.path.join(HERE, "..", "2026-11-21-homecut-why", "episodes.jsonl"))):
    eps = [json.loads(l) for l in open(p) if l.strip()]
    g = defaultdict(lambda: [0, 0, 0, 0])
    for e in eps:
        if e["type"] != "HIT" or not (reach(e) and (e.get("max_per_round") or 1) == 1 and sensed(e)):
            continue
        go = (e["phase"] or 0) >= 1
        for k in (e["opponent"], "all"):
            g[k][2 if go else 0] += 1
            g[k][3 if go else 1] += 1 if e["heals"] > 0 else 0
    print(name)
    for k in sorted(g, key=lambda x: (x == "all", x)):
        a = g[k]
        print("  %-22s PREP: healed %3d / %3d   GO or later: healed %3d / %3d" % (k, a[1], a[0], a[3], a[2]))
