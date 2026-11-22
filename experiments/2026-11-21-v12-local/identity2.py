#!/usr/bin/env python3
"""Identity check of v12 after the local verdict (SHIP2 = SHIP + turret.hold + line.duel2, docs/decisions.md af21cc0);
copy of identity.py with these pairs. Rows from the SHIP2 rerun (checks.sh b): only the rows passed are compared.

Identity check of v12 (docs/selection-argument-3.md 11, check 1). The CLI result JSON (without the replay path) of a game
of entry X in seat S against opponent O on map M, seed N is compared with that of reference entry R in the same seat,
against the same opponent, map and seed.
  python3 -I identity.py ROWS.jsonl...
Pairs:
  required  bots/v12/main_base.py and c_report_base.py (every new switch off) against bots/v11/main.py (v11 SHIP), every
            opponent, combat and economy maps
  main      bots/v12/main.py against c_report.py (same settings, loop/mistakes.md row 10); c_log_s.py (the scene entry of
            the first candidate) against c_report.py and c_log_sbase.py against c_report_base.py (the event log changes no
            decision)
  eco       every v12 entry against v11 SHIP on oresund and inari (StrikeCtl.on and HomeState.on are off there and the
            new switches read neither, except turret.*: defend() and gunners do not run on economy maps either)
  first     bots/v12/c_report.py against c_report_base.py (where they differ the first candidate acted; not a failure)"""
import json
import sys

V11 = "bots/v11/main.py"
B = "bots/v12/"
PAIRS = [("required", B + "main_base.py", V11), ("required", B + "c_report_base.py", V11),
         ("main", B + "main.py", B + "c_report.py"), ("main", B + "c_log_s2.py", B + "c_report.py"),
         ("ship2", B + "c_report.py", B + "c_report_base.py")] + \
        [("eco", B + n + ".py", V11) for n in ("main", "c_report")]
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
        if kind == "eco" and mp not in ECO:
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
        print("%-8s %-22s vs %-22s seat %s opp %-22s %-9s s%d %s" % (kind, x.split("/")[-1], ref.split("/")[-1], seat,
                                                                   opp.split("/")[-1], mp, seed, "SAME" if same else "DIFF"))
print()
for (kind, x, ref), o in tot.items():
    print("%-8s %-22s vs %-22s same %d / %d  diff: %s" % (kind, x.split("/")[-1], ref.split("/")[-1], o["same"],
                                                         o["same"] + len(o["diff"]), ", ".join(o["diff"]) or "none"))
