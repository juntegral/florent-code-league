#!/usr/bin/env python3
"""Per-seat aggregate of the paired v75 / ARM games: python3 -I agg141.py ARM RES.jsonl [RES...]"""
import json
import statistics
import sys

arm = sys.argv[1]
R = {}
for f in sys.argv[2:]:
    for line in open(f):
        d = json.loads(line)
        R[(d["us"], d["opp"], d["map"], d["seat"], d["seed"])] = d
for cell in (("sognefjord", "A"), ("sognefjord", "B"), ("hallands", "B")):
    ks = [k for k in R if k[0] == arm and k[2:4] == cell and ("v75",) + k[1:] in R]
    A = [R[k] for k in ks]
    B = [R[("v75",) + k[1:]] for k in ks]
    outs = [o for a in A for o in a.get("side_out", [])]

    def m(G, f):
        xs = [f(g) for g in G]
        xs = [x for x in xs if x is not None]
        return sum(xs) / len(xs) if xs else float("nan")

    def lives(G):
        return [x for g in G for x in g.get("cs_life", [])]
    print("%s %s pairs %d games-with-build %d builds %d | S dead<=20 %d | B dead<=20 %d left<=20 %d | "
          "alive r300 %.1f->%.1f r500 %.1f->%.1f | enTi r300 %.0f->%.0f r500 %.0f->%.0f | counter n %.1f->%.1f "
          "life med %s->%s | W %d->%d" % (
              cell[0], cell[1], len(ks), sum(1 for a in A if a.get("side_out")), len(outs),
              sum(1 for o in outs if o.get("s_died") is not None and o["s_died"] <= 20),
              sum(1 for o in outs if o.get("b_died") is not None and o["b_died"] <= 20),
              sum(1 for o in outs if o.get("b_left") is not None and o["b_left"] <= 20),
              m(B, lambda g: g.get("sp_alive", {}).get("300")), m(A, lambda g: g.get("sp_alive", {}).get("300")),
              m(B, lambda g: g.get("sp_alive", {}).get("500")), m(A, lambda g: g.get("sp_alive", {}).get("500")),
              m(B, lambda g: g.get("en_ti", {}).get("300")), m(A, lambda g: g.get("en_ti", {}).get("300")),
              m(B, lambda g: g.get("en_ti", {}).get("500")), m(A, lambda g: g.get("en_ti", {}).get("500")),
              m(B, lambda g: g.get("cs_n")), m(A, lambda g: g.get("cs_n")),
              statistics.median(lives(B)) if lives(B) else "-", statistics.median(lives(A)) if lives(A) else "-",
              sum(1 for b in B if b.get("us_w")), sum(1 for a in A if a.get("us_w"))))
