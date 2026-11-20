#!/usr/bin/env python3
"""Per (our entry, opponent): games, wins, titanium collected (sum of our seat), caught errors, timed-out turns, max exec
time per unit turn (replay, parallel runs: two at a time) and stdout tracebacks, from rungames.py rows. Local win rate is
reported only; it is not a gate (docs/selection-argument-homecut.md 8).
  python3 -I summarize.py ROWS.jsonl..."""
import json
import sys

OURS = ("bots/v10/", "bots/v4d/")
rows = [json.loads(l) for f in sys.argv[1:] for l in open(f)]
agg = {}
for d in rows:
    for us, me, opp in (("A", d["a"], d["b"]), ("B", d["b"], d["a"])):
        if not me.startswith(OURS):
            continue
        if me.startswith("bots/v4d/") and opp.startswith("bots/v10/"):
            continue
        res = d.get("res") or {}
        k = (me, opp)
        g = agg.setdefault(k, {"n": 0, "win": 0, "ti": 0, "err": 0, "tle": 0, "maxus": 0, "tb": 0, "exit": 0})
        g["n"] += 1
        g["win"] += 1 if res.get("winner") == us else 0
        g["ti"] += res.get("a_titanium_collected" if us == "A" else "b_titanium_collected", 0) or 0
        g["err"] += d["report"][us]["caught_errors"]
        rp = d.get("replay") or {}
        g["tle"] += (rp.get("tle_turns") or {}).get(us, 0)
        g["maxus"] = max(g["maxus"], (rp.get("max_exec_us") or {}).get(us, 0))
        g["tb"] += len(d.get("stderr_tb", [])) + (rp.get("stdout_errors") or 0)
        g["exit"] += 1 if d["exit"] else 0
print("%-30s %-34s %5s %5s %8s %4s %4s %6s %3s %4s" % ("entry", "opponent", "games", "wins", "ti_sum", "err", "tle", "maxus",
                                                      "tb", "exit"))
tot = {}
for (me, opp), g in sorted(agg.items()):
    print("%-30s %-34s %5d %5d %8d %4d %4d %6d %3d %4d" % (me, opp, g["n"], g["win"], g["ti"], g["err"], g["tle"], g["maxus"],
                                                          g["tb"], g["exit"]))
    t = tot.setdefault(me, {"n": 0, "win": 0, "err": 0, "tle": 0, "maxus": 0, "tb": 0, "exit": 0})
    for x in ("n", "win", "err", "tle", "tb", "exit"):
        t[x] += g[x]
    t["maxus"] = max(t["maxus"], g["maxus"])
print()
for me, t in sorted(tot.items()):
    print("%-30s %s" % (me, json.dumps(t)))
