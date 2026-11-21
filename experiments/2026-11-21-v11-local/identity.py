#!/usr/bin/env python3
"""Identity check of v11 (docs/selection-argument-2.md 11, check 1). The CLI result JSON (without the replay path) of a game
of entry X in seat S against opponent O on map M, seed N is compared with that of reference entry R in the same seat,
against the same opponent, map and seed.
  python3 -I identity.py ROWS.jsonl...
Pairs compared (each printed per game, then totalled):
  required   bots/v11/main_base.py and bots/v11/c_report_base.py against the v10 comparison entry (v10_base_report.py: bots/v10,
             v10's first candidate less gate.reserve), every opponent
  home       the same two and the v10 comparison entry against bots/v4d/c_report.py (the v4d mirror: v4d against v4d), on
             the games against v4d (where the home stays intact, the home-cut answer changes nothing)
  main       bots/v11/main.py against bots/v11/c_report.py (the same settings: loop/mistakes.md row 10)
  eco        every v11 entry against the v10 comparison entry on the economy maps (oresund, inari: section 13 / O14)
  addon      each add-on entry against bots/v11/c_report.py (the first candidate): equal where the switch's condition never
             arose; a difference is not a failure, it says the switch acted in that game"""
import json
import sys

V10B = "experiments/2026-11-21-v11-local/v10_base_report.py"
V4D = "bots/v4d/c_report.py"
PAIRS = [("required", "bots/v11/main_base.py", V10B), ("required", "bots/v11/c_report_base.py", V10B),
         ("home", "bots/v11/main_base.py", V4D), ("home", "bots/v11/c_report_base.py", V4D), ("home", V10B, V4D),
         ("main", "bots/v11/main.py", "bots/v11/c_report.py")] + \
        [("eco", "bots/v11/%s.py" % n, V10B) for n in ("main_base", "c_report_base", "main", "c_report", "c_report_first4", "c_report_replace",
                                                       "c_report_reserve2")] + \
        [("addon", "bots/v11/c_report_%s.py" % n, "bots/v11/c_report.py") for n in ("first4", "replace", "reserve2")]
rows = [json.loads(l) for f in sys.argv[1:] for l in open(f)]


def key(r):
    res = dict(r["res"] or {})
    res.pop("replay", None)
    return json.dumps(res, sort_keys=True)


games = {}       # (entry, seat, opponent, map, seed) -> result key
for r in rows:
    games[(r["a"], "A", r["b"], r["map"], r["seed"])] = key(r)
    games[(r["b"], "B", r["a"], r["map"], r["seed"])] = key(r)
tot = {}
for kind, x, ref in PAIRS:
    for (ent, seat, opp, mp, seed), k in sorted(games.items()):
        if ent != x:
            continue
        if kind == "home" and opp != V4D:
            continue
        if (kind == "eco") != (mp in ("oresund", "inari")):
            continue
        rk = (ref, seat, opp, mp, seed)
        if ref == V4D and kind == "home":
            rk = (V4D, seat, V4D, mp, seed)
        if rk not in games:
            continue
        same = games[rk] == k
        o = tot.setdefault((kind, x, ref), {"same": 0, "diff": []})
        if same:
            o["same"] += 1
        else:
            o["diff"].append("%s %s s%d seat %s" % (opp.split("/")[-1], mp, seed, seat))
        print("%-8s %-30s vs %-30s seat %s opp %-22s %-9s s%d %s" % (kind, x.split("/")[-1], ref.split("/")[-1], seat,
                                                                   opp.split("/")[-1], mp, seed, "SAME" if same else "DIFF"))
print()
for (kind, x, ref), o in tot.items():
    print("%-8s %-30s vs %-30s same %d / %d  diff: %s" % (kind, x.split("/")[-1], ref.split("/")[-1], o["same"],
                                                         o["same"] + len(o["diff"]), ", ".join(o["diff"]) or "none"))
