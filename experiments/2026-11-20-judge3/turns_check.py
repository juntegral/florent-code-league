#!/usr/bin/env python3
"""Outside the registration: game length of the full-game pairs (prereg "전판 결과 시험"). The titanium margin at the end
of a game grows with its length, so a switch that ends games sooner lowers it without playing worse.
  python3 -I experiments/2026-11-20-judge3/turns_check.py > experiments/2026-11-20-judge3/turns_check.txt"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import judge  # noqa: E402
import situations  # noqa: E402

for f in ("games_ext.jsonl", "games.jsonl"):
    rows = [json.loads(l) for l in open(os.path.join(HERE, f))]
    base = {(o["opp"], o["map"], o["seed"], o["seat"]): o for o in rows if o["kind"] == "base" and o["exit"] == 0}
    print("== %s" % f)
    for cell in sorted(set(o["cell"] for o in rows if o["kind"] == "alt")):
        ps = [(o, base[(o["opp"], o["map"], o["seed"], o["seat"])]) for o in rows
              if o["kind"] == "alt" and o["cell"] == cell and o["exit"] == 0 and o["same_prefix"]]
        dt = [o["turns"] - b["turns"] for o, b in ps]
        s = judge.summary(dt)
        both_core = [(o, b) for o, b in ps if o["win_condition"] == "core_destroyed" and b["win_condition"] == "core_destroyed"
                     and o["won"] and b["won"]]
        d2 = [o["turns"] - b["turns"] for o, b in both_core]
        print("%-52s pairs %d: turns alt - base mean %+.1f [%+.1f, %+.1f] sign-flip p %.4f; both won by core kill %d: "
              "turns diff mean %+.1f; ti margin diff where turns equal: %s" % (
                  cell[:52], len(ps), s["mean"], s["lo"], s["hi"], situations.signflip_p(dt), len(both_core),
                  sum(d2) / max(1, len(d2)),
                  [o["ti_margin"] - b["ti_margin"] for o, b in ps if o["turns"] == b["turns"]][:12]))
