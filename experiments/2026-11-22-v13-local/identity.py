#!/usr/bin/env python3
"""Identity check of v13 (docs/selection-argument-5.md 11, check 1). The CLI result JSON (without the replay path) of a game
of entry X in seat S against opponent O on map M, seed N is compared with that of reference entry R in the same seat,
against the same opponent, map and seed. Copy of experiments/2026-11-21-v12-local/identity2.py with the v13 pairs.
  python3 -I identity.py ROWS.jsonl...
Pairs:
  required  bots/v13/main_base.py and c_report_base.py (every new switch off) against bots/v12/main.py (v12 SHIP2), every
            opponent, combat and economy maps
  main      bots/v13/main.py against c_report.py, and c_log.py (FIRST with the event log) against c_report.py
  one       c_report_avoid.py and c_report_duel3.py (v12 SHIP2 + one switch) against c_report_base.py, and
            c_report_clock.py / c_report_corners.py (FIRST + one add-on) against c_report.py, against bots/v4d (no enemy
            spike there; gate.clock may differ where the core is hit in PREP: listed, not a failure by itself)
  eco       every v13 entry against v12 SHIP2 on oresund and inari
  first     bots/v13/c_report.py against c_report_base.py (where they differ the first candidate acted; not a failure)
Also (13.2 O11): per entry, inari games whose report lines count script_to_bfs > 0 (a scripted chain fell back to
chain_bfs), and the chain.avoid counters in those games."""
import json
import sys

V12 = "bots/v12/main.py"
V12R = "bots/v12/c_report.py"
B = "bots/v13/"
PAIRS = [("required", B + "main_base.py", V12), ("required", B + "c_report_base.py", V12),
         ("main", B + "main.py", B + "c_report.py"), ("main", B + "c_log.py", B + "c_report.py"),
         ("one", B + "c_report_avoid.py", B + "c_report_base.py"), ("one", B + "c_report_duel3.py", B + "c_report_base.py"),
         ("one", B + "c_report_clock.py", B + "c_report.py"), ("one", B + "c_report_corners.py", B + "c_report.py"),
         ("one", B + "c_report_raid.py", B + "c_report.py"), ("one", B + "c_report_raidkeep.py", B + "c_report.py"),
         ("first", B + "c_report.py", B + "c_report_base.py")] + \
        [("eco", B + n + ".py", V12R) for n in ("main_base", "c_report_base", "main", "c_report", "c_report_avoid",
                                                "c_report_duel3", "c_report_clock", "c_report_corners",
                                                "c_report_raid", "c_report_raidkeep")]
ECO = ("oresund", "inari")
rows = [json.loads(l) for f in sys.argv[1:] for l in open(f)]


def key(r):
    res = dict(r["res"] or {})
    res.pop("replay", None)
    return json.dumps(res, sort_keys=True)


games = {}
st = {}
for r in rows:
    games[(r["a"], "A", r["b"], r["map"], r["seed"])] = key(r)
    games[(r["b"], "B", r["a"], r["map"], r["seed"])] = key(r)
    for seat, me in (("A", r["a"]), ("B", r["b"])):
        st[(me, seat, r["b"] if seat == "A" else r["a"], r["map"], r["seed"])] = (r.get("c3c6") or {}).get(seat, {})
# bots/v12/main.py and c_report.py run the same settings (bots/v12/c_report.py); the required pairs use main.py rows,
# the eco pairs c_report.py rows (both are in i_eco: bots/v12/c_report.py only)
tot = {}
for kind, x, ref in PAIRS:
    for (ent, seat, opp, mp, seed), k in sorted(games.items()):
        if ent != x:
            continue
        if kind == "eco" and mp not in ECO:
            continue
        if kind in ("required", "main", "one", "first") and mp in ECO:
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
print()
print("13.2 O11 (inari): games of each entry with script_to_bfs > 0 in its report lines (only report entries print them)")
for (me, seat, opp, mp, seed), s in sorted(st.items()):
    if mp != "inari" or not me.startswith(("bots/v13/c_report", "bots/v12/c_report")):
        continue
    av = {k: v for k, v in s.items() if k.startswith(("avoid_", "av_"))}
    print("  %-28s seat %s vs %-20s script_to_bfs %s avoid %s" % (me, seat, opp.split("/")[-1], s.get("script_to_bfs", 0),
                                                                  av or "-"))
