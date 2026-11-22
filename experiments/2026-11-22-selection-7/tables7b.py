#!/usr/bin/env python3
"""Selection argument 7: the per-map view of count7_games.jsonl (tables7.py classes hide heimaey, D 21 just over the
near cut). Counts only.  python3 -I experiments/2026-11-22-selection-7/tables7b.py > experiments/2026-11-22-selection-7/tables7b.txt"""
import json
import os
import statistics as stt
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(os.path.join(HERE, "count7_games.jsonl"))]
LABS = ("TURN", "POS", "TI", "LOGIC")


def sh(g, lo, hi):
    s = [v for k, v in g["samples"].items() if lo <= int(k) <= hi]
    c = Counter(v["lab"]["main"] for v in s)
    return {L: c[L] / len(s) for L in LABS} if s else None


def med(xs):
    xs = [x for x in xs if x is not None]
    return stt.median(xs) if xs else None


print("map pop out  n | W1 share TURN POS TI LOGIC | W2 share TURN POS TI LOGIC | EHELD AMMO_SG AMMO_SPK (W1 games) |"
      " Ti conn  V conn  ammo24 | wins: core_destroyed / salvo<=r250 | losses ended<=r250 | builders@TURN ti@TURN")
for m in sorted(set(g["map"] for g in rows)):
    for p in ("band", "top8"):
        for w in (True, False):
            gs = [g for g in rows if g["map"] == m and g["pop"] == p and g["won"] == w]
            if not gs:
                continue
            a = [sh(g, 5, 100) for g in gs if sh(g, 5, 100)]
            b = [sh(g, 105, 250) for g in gs if sh(g, 105, 250)]
            A = [sum(x[L] for x in a) / len(a) for L in LABS]
            B = [sum(x[L] for x in b) / len(b) for L in LABS] if b else [0] * 4

            def anyw(k):
                return sum(1 for g in gs if any((v[k] > 0 if k == "eheld" else v[k]) for kk, v in g["samples"].items() if int(kk) <= 100))
            ts = [v for g in gs for kk, v in g["samples"].items() if int(kk) <= 100 and v["lab"]["main"] == "TURN"]
            print("%-9s %-4s %s %3d | %.2f %.2f %.2f %.2f | %.2f %.2f %.2f %.2f | %3d %3d %3d | %s %s %s | %s / %s | %s | %s %s" % (
                m, p, "W" if w else "L", len(gs), *A, *B, anyw("eheld"), anyw("ammo_sg"), anyw("ammo_spk"),
                med([g["t_conn1"] for g in gs]), med([g["v_conn1"] for g in gs]), med([g["ammo24"] for g in gs]),
                sum(g["wc"] == "core_destroyed" for g in gs) if w else "-",
                sum(1 for g in gs if g["wc"] == "core_destroyed" and g["sent_fire"] > 0 and g["first_sent"] is not None and g["first_sent"] <= 250) if w else "-",
                "-" if w else sum(g["rounds"] <= 251 for g in gs),
                med([v["nb"] for v in ts]), med([v["ti"] for v in ts])))
print("\nopponents of the top8 rows:", dict(Counter(g["opp"] for g in rows if g["pop"] == "top8")))
print("EMPEROR Tung rows by version and map:", sorted(Counter((g["ver"], g["map"], g["won"]) for g in rows if g["opp"] in ("EMPEROR Tung", "we eat rocks")).items()))
