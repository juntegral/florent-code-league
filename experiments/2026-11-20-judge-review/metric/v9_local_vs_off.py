#!/usr/bin/env python3
"""Re-count the v9 local experiment (experiments/2026-11-20-v9-local, c_local.jsonl vs c_off.jsonl) for the
graph-free arm chain.local_guard against the off arm (= v4d): full local games against bots/_probe/spike_raider.py,
spike_mine.py, spike_mine_repair.py and bots/v4d, 8 maps x 2 seats x seeds 1-2. Paired by (opponent, map, seat, seed);
win = 1 / 0.5 / 0; titanium collected at r300 (or the last round) as in that folder's summarize.py; final titanium
collected. Sign-flip p from tools/replay/situations.signflip_p. Reads only that folder's jsonl (no game is run).
  python3 -I experiments/2026-11-20-judge-review/metric/v9_local_vs_off.py > v9_local_vs_off.txt"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
V9 = os.path.join(ROOT, "experiments", "2026-11-20-v9-local")
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import situations  # noqa: E402

ARM = {"local": "bots/v9/c_report_local.py", "off": "bots/v9/c_report_off.py"}


def val(d, bot):
    t = "A" if d["a"] == bot else "B"
    opp = d["b"] if t == "A" else d["a"]
    ca = d.get("replay", {}).get("collected_at", {}).get("300")
    ti300 = ca[t] if ca else d["res"][t.lower() + "_titanium_collected"]
    w = d["res"]["winner"]
    win = 0.5 if w is None else (1.0 if w == t else 0.0)
    return (opp, d["map"], t, d["seed"]), {"win": win, "ti300": ti300,
                                            "ti_final": d["res"][t.lower() + "_titanium_collected"],
                                            "turns": d["res"]["turns"], "wc": d["res"]["win_condition"]}


V = {}
for arm, bot in ARM.items():
    for l in open(os.path.join(V9, "c_%s.jsonl" % arm)):
        d = json.loads(l)
        if d["exit"] != 0 or d["res"] is None:
            print("EXIT %s %s" % (d["exit"], d["cmd"]))
            continue
        k, v = val(d, bot)
        V.setdefault(k, {})[arm] = v
keys = sorted(k for k in V if len(V[k]) == 2)
print("paired keys: %d" % len(keys))
for opp in sorted({k[0] for k in keys}) + ["ALL"]:
    ks = [k for k in keys if opp == "ALL" or k[0] == opp]
    for m in ("win", "ti300", "ti_final"):
        d = [V[k]["local"][m] - V[k]["off"][m] for k in ks]
        p = situations.signflip_p(d)
        print("  %-34s %-8s n %3d  local-off mean %+8.2f  (+ %d, - %d, 0 %d)  p %.4f  | sum local %.1f off %.1f" %
              (opp, m, len(d), sum(d) / len(d), sum(1 for x in d if x > 0), sum(1 for x in d if x < 0),
               sum(1 for x in d if x == 0), p, sum(V[k]["local"][m] for k in ks), sum(V[k]["off"][m] for k in ks)))
