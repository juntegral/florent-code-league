#!/usr/bin/env python3
"""Identity check of v14. The CLI result JSON (without the replay path) of a game of entry X in seat S against opponent O
on map M, seed N is compared with that of reference entry R in the same seat, against the same opponent, map and seed.
v14 copy of the pairing logic of experiments/2026-11-22-v13-local/identity.py.
  python3 -I identity14.py ROWS.jsonl...
Pairs:
  required  bots/v14/main_base.py and c_report_base.py (every new switch off) against bots/v13/main.py (v13 SHIP3), every
            opponent, the combat maps
  main      per arm, the entries that must play alike: arm A main.py = c_report.py = c_log.py = main_armA.py =
            c_report_armA.py; arm C main_armC.py = c_report_armC.py = c_log_armC.py (against v4d, the combat maps)
  eco       main_base.py, main.py (arm A), main_armC.py and c_report_first.py against bots/v13/main.py on oresund and inari
            (claim.* and posture.split do not act on economy or scripted maps; listed, a difference is read, not assumed)"""
import json
import sys

V13 = "bots/v13/main.py"
B = "bots/v14/"
PAIRS = [("required", B + "main_base.py", V13), ("required", B + "c_report_base.py", V13),
         ("main", B + "c_report.py", B + "main.py"), ("main", B + "c_log.py", B + "main.py"),
         ("main", B + "main_armA.py", B + "main.py"), ("main", B + "c_report_armA.py", B + "main.py"),
         ("main", B + "c_report_armC.py", B + "main_armC.py"), ("main", B + "c_log_armC.py", B + "main_armC.py")] + \
        [("eco", B + n + ".py", V13) for n in ("main_base", "main", "main_armC", "c_report_first")]
ECO = ("oresund", "inari")
rows = [json.loads(l) for f in sys.argv[1:] for l in open(f)]


def key(r):
    res = dict(r["res"] or {})
    res.pop("replay", None)
    return json.dumps(res, sort_keys=True)


games = {}
for r in rows:
    games[(r["a"], "A", r["b"], r["map"], r["seed"])] = key(r)
    games[(r["b"], "B", r["a"], r["map"], r["seed"])] = key(r)
tot = {}
for kind, x, ref in PAIRS:
    for (ent, seat, opp, mp, seed), k in sorted(games.items()):
        if ent != x:
            continue
        if (kind == "eco") != (mp in ECO):
            continue
        rk = (ref, seat, opp, mp, seed)
        if rk not in games:
            continue
        same = games[rk] == k
        o = tot.setdefault((kind, x, ref), {"same": 0, "diff": []})
        if same:
            o["same"] += 1
        else:
            o["diff"].append("%s %s s%d seat %s" % (opp.split("/")[-1], mp, seed, seat))
        print("%-8s %-20s vs %-14s seat %s opp %-22s %-9s s%d %s" % (kind, x.split("/")[-1], ref.split("/")[-2] + "/" +
                                                                   ref.split("/")[-1], seat, opp.split("/")[-1], mp,
                                                                   seed, "SAME" if same else "DIFF"))
print()
for (kind, x, ref), o in tot.items():
    print("%-8s %-20s vs %-18s same %d / %d  diff: %s" % (kind, x.split("/")[-1], "/".join(ref.split("/")[-2:]),
                                                         o["same"], o["same"] + len(o["diff"]),
                                                         ", ".join(o["diff"]) or "none"))
errs = 0
mx = 0
for r in rows:
    rp = r.get("replay") or {}
    seats = [t for t, e in (("A", r["a"]), ("B", r["b"])) if e.startswith("bots/v14/")]
    tle = sum((rp.get("tle_turns") or {}).get(t, 0) for t in seats)
    cau = sum(r["report"][t]["caught_errors"] for t in seats)
    mx = max([mx] + [(rp.get("max_exec_us") or {}).get(t, 0) for t in seats])
    # stdout tracebacks are not split by seat in the row: any counts
    if r["exit"] != 0 or r.get("stderr_tb") or rp.get("stdout_errors") or tle or cau or not rp:
        errs += 1
        print("PROBLEM", r["a"], r["b"], r["map"], r["seed"], r["exit"], r.get("stderr_tb"), rp.get("stdout_errors"), tle,
              cau)
print("games %d; v14 seats: exit code, traceback, stdout error, timed-out turn, caught error or no replay in %d games; "
      "max unit-turn time of a v14 seat %d us (2 games at a time)" % (len(rows), errs, mx))
