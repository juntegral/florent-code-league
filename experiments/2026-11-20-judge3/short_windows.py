#!/usr/bin/env python3
"""Outside the registration: what the "drop windows shorter than H" rule removed (judge phase 3). A window is short only
when the game ended inside it. For each dropped (cell, alternative, game): which arm's game ended first and how (the
enemy core destroyed = we won).
  python3 -I experiments/2026-11-20-judge3/short_windows.py > experiments/2026-11-20-judge3/short_windows.txt"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import judge  # noqa: E402

br = [json.loads(l) for l in open(os.path.join(HERE, "branches.jsonl"))]
cells = json.load(open(os.path.join(HERE, "cells_chosen.json")))
by = {(o["gid"], o["R"], o["alt"]): o for o in br}
cnt = {}
for c in cells:
    for g, R in c["games"]:
        b = by[(g, R, "none")]["m"]
        for alt in judge.ALTS:
            a = by[(g, R, alt)]["m"]
            if a["h"] == judge.H and b["h"] == judge.H:
                continue
            k = (c["cell"], alt)
            x = cnt.setdefault(k, {"dropped": 0, "alt_ended_first_we_won": 0, "base_ended_first_we_won": 0,
                                   "same_round_we_won": 0, "other": 0})
            x["dropped"] += 1
            aw, bw = a["d_enemy_core"] <= -500 + 1e-9 or a["h"] < judge.H, b["h"] < judge.H
            if a["h"] < b["h"] and a["d_core"] > -500:
                x["alt_ended_first_we_won"] += 1
            elif b["h"] < a["h"] and b["d_core"] > -500:
                x["base_ended_first_we_won"] += 1
            elif a["h"] == b["h"] and a["d_core"] > -500:
                x["same_round_we_won"] += 1
            else:
                x["other"] += 1
tot = {}
for (cell, alt), x in sorted(cnt.items()):
    print("%-58s %-12s %s" % (cell[:58], alt, json.dumps(x, sort_keys=True)))
    for k, v in x.items():
        tot.setdefault(alt, {}).setdefault(k, 0)
        tot[alt][k] += v
print("\nper alternative:")
for alt, x in sorted(tot.items()):
    print("  %-12s %s" % (alt, json.dumps(x, sort_keys=True)))
print("\n(our core HP never reached 0 in any short window: we lost no game inside a window)" if all(
    by[k]["m"]["d_core"] > -500 for k in by if "m" in by[k] and by[k]["m"]["h"] < judge.H) else "\nsome short window ended "
      "with our core destroyed")
