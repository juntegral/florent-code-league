#!/usr/bin/env python3
"""Our side's max unit-turn time (replay max_exec_us of the seat the entry plays) per arm of the switch-on grid, and the
same restricted to the games where the switch's log fired (fixed arm). These runs were 2 games at a time beside another
agent's games, so the numbers carry machine load (experiments/2026-11-25-build-c1b1 README 4).
  python3 -I cpu.py DIR"""
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import actions  # noqa: E402

d = sys.argv[1]
arms = {"on_bmark": "id_bmark.py", "on_before": "id_sen.py", "on_after": "id_sen.py"}
rows = {a: actions.load(os.path.join(d, "rows_%s.jsonl" % a), e) for a, e in arms.items()}
fired = set(k for k, r in rows["on_after"].items() if actions.dls(r["replay_path"], k[0]))
for a in arms:
    us = {k: ((r.get("replay") or {}).get("max_exec_us") or {}).get(k[0], 0) for k, r in rows[a].items()}
    tle = sum(sum(((r.get("replay") or {}).get("tle_turns") or {}).values()) for r in rows[a].values())
    f = [us[k] for k in fired]
    print("%-10s games %d: max %d us, median of game maxima %d us; the %d games the fixed log fired in: max %d, median %d;"
          " timed-out turns %d" % (a, len(us), max(us.values()), statistics.median(us.values()), len(f), max(f),
                                   statistics.median(f), tle))
