#!/usr/bin/env python3
"""Table of srv132.jsonl by (opponent, map, seat): python3 -I sum_srv132.py srv132.jsonl"""
import json
import sys
from collections import defaultdict

g = defaultdict(list)
for line in open(sys.argv[1]):
    o = json.loads(line)
    if "err" in o:
        continue
    opp = o["opp"] if o["opp"] in ("TF", "Clankers") else "other"
    g[(opp, o["map"], o["seat"])].append(o)
print("| opp map seat | games (our L) | our enemy-side spikes | mean life | died | hits: enemy spike / builder / turret"
      " | killed by (spike / builder / turret / none seen) | with counter spike (median rounds after) | max enemy spikes"
      " reaching 1 / 2+ | our heals | enemy heals on those | alive r300 / r500 (games) |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|")
for k in sorted(g):
    G = g[k]
    sp = [s for o in G for s in o["spikes"]]
    nl = sum(1 for o in G if o["result"] is not None and o["result"] < 0.5)
    died = [s for s in sp if s["died"] is not None]
    hs = sum(s["hits_spike"] for s in sp)
    hb = sum(s["hits_builder"] for s in sp)
    ht = sum(s["hits_turret"] for s in sp)
    kb = {"spike": 0, "builder": 0, "turret": 0, "none": 0}
    for s in died:
        dmg = {"spike": 12 * s["hits_spike"], "builder": 2 * s["hits_builder"], "turret": 5 * s["hits_turret"]}
        m = max(dmg, key=dmg.get)
        kb[m if dmg[m] else "none"] += 1
    cnt = [s for s in sp if s["counter"]]
    cdr = sorted(s["counter_dr"] for s in cnt)
    m1 = sum(1 for s in sp if s["max_hit"] == 1)
    m2 = sum(1 for s in sp if s["max_hit"] >= 2)
    a3 = [o["alive"].get("300") for o in G if "300" in o["alive"]]
    a5 = [o["alive"].get("500") for o in G if "500" in o["alive"]]
    life = sum(s["life"] for s in sp) / len(sp) if sp else 0
    print("| %s %s %s | %d (%d) | %d | %.0f | %d | %d / %d / %d | %d / %d / %d / %d | %d (%s) | %d / %d | %d | %d | %s / %s (%d / %d) |" % (
        k[0], k[1], k[2], len(G), nl, len(sp), life, len(died), hs, hb, ht, kb["spike"], kb["builder"], kb["turret"],
        kb["none"], len(cnt), cdr[len(cdr) // 2] if cdr else "-", m1, m2, sum(s["our_heals"] for s in sp),
        sum(s["en_heals"] for s in sp), "%.1f" % (sum(a3) / len(a3)) if a3 else "-",
        "%.1f" % (sum(a5) / len(a5)) if a5 else "-", len(a3), len(a5)))
