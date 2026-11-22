#!/usr/bin/env python3
"""Review of selection argument 7: counts over count7_games.jsonl only (no game decoded, no server call).
  python3 -I experiments/2026-11-22-selection-7/review/rv1.py > experiments/2026-11-22-selection-7/review/rv1.txt
Sections
  A  wins and win rates by population x map class (pit / near / far as in count7.py), and the opponents of top8 rows
  B  losses: did our salvo go out (first sentinel placed <= r250, sentinel shots > 0), by population x class (R4)
  C  near maps: win rate by v_first (V connected before Ti) and by map, per population
  D  POS samples that have free Ti ore but no modelled chain (c_min None): share of POS, W1 / W2
  E  titanium vs the salvo's own titanium gate: need_ti(scale) = 1.1 * sum_k<4 floor(30 (s + 0.2k))
     (bots/v13/strike.py:13-23, gate min(fire_ti 420, need_ti) at strike.py:255); share of samples with ti < gate, by label
  F  W1 label share by sample round (all non-pit games), to see where TI sits
  G  first sentinel round in near / far salvo wins (distribution), band vs top8"""
import json, os, statistics as S
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(os.path.join(HERE, "..", "count7_games.jsonl"))]
def cls(x):
    h = x["half"]
    if h["pit"]: return "pit"
    return "near" if h["D"] is not None and h["D"] <= 20 else "far"
def q(xs):
    xs = sorted(xs)
    if not xs: return "-"
    return "n %d  p25 %s  med %s  p75 %s" % (len(xs), xs[len(xs)//4], S.median(xs), xs[(3*len(xs))//4])
print("A. wins / games by population x class")
for p in ("band", "top8"):
    for c in ("pit", "near", "far"):
        g = [x for x in rows if x["pop"] == p and cls(x) == c]
        w = sum(x["won"] for x in g)
        print("  %-4s %-4s games %3d wins %3d rate %.2f" % (p, c, len(g), w, w / len(g) if g else 0))
t8 = [x for x in rows if x["pop"] == "top8"]
print("  top8 wins by class:", dict(Counter(cls(x) for x in t8 if x["won"])))
print("  top8 rows by opponent:", dict(Counter(x["opp"] for x in t8).most_common()))
print("  top8 rows by rank:", dict(sorted(Counter(x["rank"] for x in t8).items())))
print("  top8 non-pit wins by opponent:", dict(Counter(x["opp"] for x in t8 if x["won"] and cls(x) != "pit")))
print("  top8 rows by version:", dict(Counter(x["ver"] for x in t8)))
print()
print("B. losses: salvo out? (first sentinel <= 250 / sentinel shots > 0)")
for p in ("band", "top8"):
    for c in ("near", "far"):
        for w in (True, False):
            g = [x for x in rows if x["pop"] == p and cls(x) == c and x["won"] == w]
            fs = sum(1 for x in g if x["first_sent"] is not None and x["first_sent"] <= 250)
            sf = sum(1 for x in g if x["sent_fire"] > 0)
            print("  %-4s %-4s %s n %3d  first sentinel<=r250 %3d (%.2f)  any sentinel shot %3d (%.2f)" % (
                p, c, "W" if w else "L", len(g), fs, fs / len(g) if g else 0, sf, sf / len(g) if g else 0))
print()
print("C. near maps: win rate by v_first")
for p in ("band", "top8"):
    for m in ("fano", "tjorn", "senja", "ALL"):
        g = [x for x in rows if x["pop"] == p and cls(x) == "near" and (m == "ALL" or x["map"] == m)]
        for vf in (True, False):
            gg = [x for x in g if (x["v_conn1"] is not None and (x["t_conn1"] is None or x["v_conn1"] < x["t_conn1"])) == vf]
            w = sum(x["won"] for x in gg)
            print("  %-4s %-6s v_first %-5s n %3d wins %3d" % (p, m, vf, len(gg), w))
print()
print("D. POS samples with free Ti ore but c_min None (no modelled chain)")
for W, lo, hi in (("W1", 5, 100), ("W2", 105, 250)):
    for c in ("near", "far", "pit"):
        tot = art = 0
        for x in rows:
            if cls(x) != c: continue
            for k, v in x["samples"].items():
                if lo <= int(k) <= hi and v["lab"]["main"] == "POS":
                    tot += 1
                    art += v["n_free_t"] > 0
        print("  %s %-4s POS samples %5d  of which free Ti ore > 0 %5d (%.2f)" % (W, c, tot, art, art / tot if tot else 0))
print()
def need(s):
    return 1.1 * sum(int(30 * (s + 0.2 * k)) for k in range(4))
print("E. ti below the salvo's titanium gate min(420, need_ti(scale)), by label (non-pit games)")
for W, lo, hi in (("W1", 5, 100), ("W2", 105, 250)):
    for p in ("band", "top8"):
        agg = defaultdict(lambda: [0, 0])
        for x in rows:
            if x["pop"] != p or cls(x) == "pit": continue
            for k, v in x["samples"].items():
                if lo <= int(k) <= hi:
                    L = v["lab"]["main"]
                    agg[L][0] += 1
                    agg[L][1] += v["ti"] < min(420, need(v["scale"]))
        print("  %s %-4s " % (W, p) + "  ".join("%s %d/%d (%.2f)" % (L, agg[L][1], agg[L][0], agg[L][1] / agg[L][0]) for L in ("TURN", "POS", "TI", "LOGIC") if agg[L][0]))
print()
print("F. W1 label share by sample round, non-pit games (main rule)")
for r in (5, 10, 15, 20, 25, 30, 40, 50, 60, 70, 80, 90, 100):
    c = Counter(x["samples"][str(r)]["lab"]["main"] for x in rows if cls(x) != "pit" and str(r) in x["samples"])
    n = sum(c.values())
    print("  r%-3d n %3d  " % (r, n) + "  ".join("%s %.2f" % (L, c[L] / n) for L in ("TURN", "POS", "TI", "LOGIC")))
print()
print("G. first sentinel round in salvo wins (sentinel shots > 0, core destroyed)")
for p in ("band", "top8"):
    for c in ("near", "far"):
        xs = [x["first_sent"] for x in rows if x["pop"] == p and cls(x) == c and x["won"] and x["sent_fire"] > 0 and x["first_sent"] is not None]
        print("  %-4s %-4s first sentinel %s" % (p, c, q(xs)))
