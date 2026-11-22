#!/usr/bin/env python3
"""Per-hypothesis tallies over the four S1' games from read_s1p.json (run read_s1p.py first).
Usage: python3 -I experiments/scout/2026-11-22-S1p/tally.py > experiments/scout/2026-11-22-S1p/tally.txt"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
gs = json.load(open(os.path.join(HERE, "read_s1p.json")))
tm, tt = 0, 0
for g in gs:
    F = g["focus"]
    O = "B" if F == "A" else "A"
    won = g["winner"] == F
    e1 = g["e1"]
    o_first = g["cuts"][O][0]["r"] if g["cuts"][O] else None
    print("%s %s %s focus %s %s" % (g["id"], g["map"], "won" if won else "lost", g["teams"][F][0], g["win_condition"]))
    print("  E1 home_cut r%s, F inflicted within +-30: %d %s; F's first inflicted cut r%s; O's first cut of F r%s; cuts F suffered %d, F inflicted %d"
          % (e1["home_cut"], e1["inflicted_pm30"], e1["inflicted_rounds"], o_first, g["cuts"][F][0]["r"], len(g["cuts"][F]), len(g["cuts"][O])))
    d = [x[1] for x in e1["conn_diff_F_minus_O"]]
    print("  E1 conn(F)-conn(O) every 5 rounds over +-30: min %d max %d" % (min(d), max(d)))
    for side in ("F", "O"):
        e2 = g["e2"][side]
        if e2:
            print("  E2 %s before its first cut r%d: connected %d, entrances %d, lost by the cut tile %d, line tiles %d" % (
                side, e2["round"] + 1, e2["harvesters_connected"], e2["entrances"], e2["lost_by_cut_tile"], e2["line_tiles"]))
    for t, side in ((F, "F"), (O, "O")):
        mp = [m for m in g["mines_placed"] if m["team"] == t]
        trig = [m for m in g["mine_triggers"] if m["victim_team"] and m["victim_team"] != t]
        own = sum(1 for m in mp if m["side"] == "own")
        tm += len(mp)
        tt += len(trig)
        print("  E3 %s mines placed %d (own side %d), enemy builders killed by them %d at %s" % (
            side, len(mp), own, len(trig), [m["r"] for m in trig]))
        bd = g["builder_deaths"][t]
        print("     %s builders lost by cause %s" % (side, json.dumps(bd, sort_keys=True)))
    e4 = g["e4"]
    print("  E4 F built after its first cut %s; first F damage to O core r%s; O core hp at end %d" % (
        json.dumps(e4["built_after_cut"], sort_keys=True), e4["first_dmg_to_O_core"], e4["O_core_hp_end"]))
print("all four games: mines placed %d, mine triggers on enemy builders %d" % (tm, tt))
