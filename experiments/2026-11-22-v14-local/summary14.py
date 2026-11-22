#!/usr/bin/env python3
"""Counts quoted in record.json (report only): per v14 scene entry, the pairings of the scene grid that entry won and the
base (c_log_base = v13 SHIP3) lost and the other way, with the base's win condition in the base-only ones; the max
unit-turn time of a v14 seat in cpu_solo.txt and cpu_rerun.txt (solo runs) and in the parallel grids; the scene rows
with a problem in a v14 seat.
  python3 -I summary14.py > summary.txt"""
import collections
import glob
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
R = {}
rows = []
for f in sorted(glob.glob(os.path.join(HERE, "s_grid_r*.jsonl"))):
    for l in open(f):
        r = json.loads(l)
        rows.append(r)
        us = "A" if r["a"].startswith("bots/v14") else "B"
        ent = (r["a"] if us == "A" else r["b"]).split("/")[-1]
        opp = (r["b"] if us == "A" else r["a"]).split("/")[-1]
        res = r["res"]
        R[(ent, opp, r["map"], r["seed"], us)] = (res["winner"] == us, res["win_condition"], res["turns"])
print("scene grid rows %d" % len(rows))
for ent in sorted(set(k[0] for k in R) - {"c_log_base.py"}):
    c = collections.Counter()
    why = collections.Counter()
    for (e, o, m, s, u), v in R.items():
        if e != ent:
            continue
        b = R.get(("c_log_base.py", o, m, s, u))
        if b is None:
            continue
        c["pairs"] += 1
        c["wins"] += v[0]
        c["base_wins"] += b[0]
        if b[0] and not v[0]:
            c["base_only"] += 1
            why["base won by " + b[1]] += 1
        if v[0] and not b[0]:
            c["entry_only"] += 1
    print("%-16s %s | base-only pairings by the base's win condition %s" % (ent, dict(c), dict(why)))
mx = 0
for f in glob.glob(os.path.join(HERE, "s_grid_r*.jsonl")) + glob.glob(os.path.join(HERE, "i_*_r*.jsonl")):
    for l in open(f):
        r = json.loads(l)
        for t, e in (("A", r["a"]), ("B", r["b"])):
            if e.startswith("bots/v14") and r.get("replay"):
                mx = max(mx, r["replay"]["max_exec_us"][t])
print("max unit-turn time of a v14 seat in the parallel grids (2 games at a time): %d us" % mx)
for fn in ("cpu_solo.txt", "cpu_rerun.txt"):
    vals = []
    slow = 0
    tle = 0
    for ln in open(os.path.join(HERE, fn)):
        m = re.search(r"(bots/v14/\S+)\s+max_us\s+(\d+)", ln)
        if m:
            vals.append((int(m.group(2)), m.group(1)))
            s5 = re.search(r"turns >= 5 ms (\d+)", ln)
            tl = re.search(r"tle (\d+)", ln)
            slow += int(s5.group(1)) if s5 else 0
            tle += int(tl.group(1)) if tl else 0
    vals.sort()
    print("%s: v14 seats %d, max %s, second %s, turns >= 5 ms %d, timed-out turns %d" % (
        fn, len(vals), vals[-1] if vals else None, vals[-2] if len(vals) > 1 else None, slow, tle))
bad = 0
tle = []
for r in rows:
    rp = r.get("replay") or {}
    for t, e in (("A", r["a"]), ("B", r["b"])):
        if not e.startswith("bots/v14"):
            continue
        if r["exit"] or r.get("stderr_tb") or rp.get("stdout_errors") or r["report"][t]["caught_errors"] or not rp:
            bad += 1
        if (rp.get("tle_turns") or {}).get(t):
            tle.append((r["a"], r["b"], r["map"], t, rp["max_exec_us"][t]))
print("scene grid: v14 seats with an exit code, traceback, stdout error, caught error or no replay: %d; with a timed-out "
      "turn: %d %s" % (bad, len(tle), tle))
