"""v91: enemy builders that entered our half (ext91.py 'intr'), per (map, seat), losses vs wins: how many per game, entry
round, walked or thrown, rounds on our half before any of ours damaged it (or never), how it died (mine / other / lived),
structures it built on our half and their base Ti, our Ti stock and ammo at entry and the max while it stayed.
Only builders that built at least one structure on our half count as intruders (a builder that only passes through
does no harm). R1: entry by this round.
  python3 -I intr91.py EXT [R1=200] [--json OUT]"""
import collections
import json
import statistics
import sys

a = [x for x in sys.argv[1:] if not x.startswith("--")]
EXT = a[0]
R1 = int(a[1]) if len(a) > 1 else 200
OUT = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
COST = {"spike": 20, "sentinel": 30, "gunner": 20, "launcher": 20, "mine": 6, "barrier": 3, "conveyor": 3, "splitter": 6,
        "harvester": 20}
HARM = ("spike", "sentinel", "gunner", "launcher", "mine")
G = [json.loads(l) for l in open(EXT)]
G = [g for g in G if "err" not in g]
cells = collections.defaultdict(list)
for g in G:
    cells[(g["map"], g["seat"])].append(g)


def med(v):
    return int(statistics.median(v)) if v else None


out = {}
print("per (map, seat), losses | wins: intruders/game (built a harmful structure on our half, entry <= r%d); entry round "
      "median; thrown share; response = rounds from entry to first damage by us (median; share never hit before it built "
      "its first structure); died to a mine; structures built (Ti); our Ti / ammo at entry (median) and max while it stayed" % R1)
for (m, s), gs in sorted(cells.items()):
    row = {}
    for lab, sub in (("L", [g for g in gs if not g["uswin"]]), ("W", [g for g in gs if g["uswin"]])):
        I = []
        for g in sub:
            for b in g["intr"]:
                hb = [x for x in b["built"] if x[1] in HARM]
                if b["entry"][0] <= R1 and hb:
                    I.append((g, b, hb))
        n = len(sub)
        if not n:
            row[lab] = None
            continue
        resp = [b["first_dmg"] - b["entry"][0] for (_, b, _) in I if b["first_dmg"] is not None]
        late = sum(1 for (_, b, hb) in I if b["first_dmg"] is None or b["first_dmg"] > hb[0][0])
        ti_spent = [sum(COST.get(x[1], 0) for x in hb) for (_, b, hb) in I]
        row[lab] = {"games": n, "intruders": len(I), "per_game": round(len(I) / n, 2),
                    "entry_med": med([b["entry"][0] for (_, b, _) in I]),
                    "thrown": round(sum(b["thrown"] for (_, b, _) in I) / max(1, len(I)), 2),
                    "resp_med": med(resp), "never_hit_before_first_build": round(late / max(1, len(I)), 2),
                    "mine_killed": sum(1 for (_, b, _) in I if b["mine_kill"] is not None),
                    "lived": sum(1 for (_, b, _) in I if b["died"] is None),
                    "built_med": med([len(hb) for (_, _, hb) in I]), "built_ti_med": med(ti_spent),
                    "built_ti_sum_per_game": round(sum(ti_spent) / n),
                    "our_ti_entry_med": med([b["ti0"] for (_, b, _) in I if b["ti0"] is not None]),
                    "our_ammo_entry_med": med([b["ammo0"] for (_, b, _) in I if b["ammo0"] is not None]),
                    "our_ti_max_med": med([b["ti_max"] for (_, b, _) in I if b["ti_max"] is not None]),
                    "our_ammo_max_med": med([b["ammo_max"] for (_, b, _) in I if b["ammo_max"] is not None])}
    out["%s_%s" % (m, s)] = row
    for lab in ("L", "W"):
        r = row[lab]
        if not r:
            continue
        print("%-13s %s n=%3d intr/g %.2f entry %4s thrown %.2f resp %4s nohit %.2f mine %3d lived %3d built %s (%s Ti, %4d Ti/g) "
              "ourTi %s ammo %s | max Ti %s ammo %s" % (
                  "%s_%s" % (m, s), lab, r["games"], r["per_game"], r["entry_med"], r["thrown"], r["resp_med"],
                  r["never_hit_before_first_build"], r["mine_killed"], r["lived"], r["built_med"], r["built_ti_med"],
                  r["built_ti_sum_per_game"], r["our_ti_entry_med"], r["our_ammo_entry_med"], r["our_ti_max_med"],
                  r["our_ammo_max_med"]))
if OUT:
    json.dump({"r1": R1, "cells": out}, open(OUT, "w"), indent=1)
