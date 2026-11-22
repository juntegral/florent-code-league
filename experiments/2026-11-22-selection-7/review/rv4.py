#!/usr/bin/env python3
"""Review of selection argument 7: more counts over count7_games.jsonl only (no decoding).
  python3 -I experiments/2026-11-22-selection-7/review/rv4.py > experiments/2026-11-22-selection-7/review/rv4.txt
  A  dovre + hallands games and v_first among them (P9 "0/220")
  B  the 500 Ti start (doc:1683) puts every game above the salvo's titanium gate at r5, so B looks at the window
     before the salvo instead: share of grid samples r in [40, first sentinel - 15] (salvo wins) or [40, 250]
     (games without a sentinel by r250) with ti < min(420, need_ti(scale)) (bots/v13/strike.py:13-23, :255)
  C  top8 losses on near maps that ended by core destruction: their W1 majority label and whether we had connected
     voltium before r30 (v_conn1 <= 30)"""
import json, os, statistics as S
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(os.path.join(HERE, "..", "count7_games.jsonl"))]
def cls(x):
    h = x["half"]
    return "pit" if h["pit"] else ("near" if h["D"] is not None and h["D"] <= 20 else "far")
def need(s):
    return 1.1 * sum(int(30 * (s + 0.2 * k)) for k in range(4))
dh = [x for x in rows if x["map"] in ("dovre", "hallands")]
vf = sum(1 for x in dh if x["v_conn1"] is not None and (x["t_conn1"] is None or x["v_conn1"] < x["t_conn1"]))
print("A. dovre+hallands games %d, v_first %d" % (len(dh), vf))
print("\nB. share of samples with ti below the salvo titanium gate, r40 .. (first sentinel - 15) or .. r250")
for p in ("band", "top8"):
    for c in ("near", "far"):
        for salvo in (True, False):
            n = k = 0
            ng = 0
            for x in rows:
                if x["pop"] != p or cls(x) != c:
                    continue
                fs = x["first_sent"] if x["first_sent"] is not None and x["first_sent"] <= 250 else None
                if (fs is not None) != salvo:
                    continue
                hi = fs - 15 if fs is not None else 250
                ng += 1
                for kk, v in x["samples"].items():
                    if 40 <= int(kk) <= hi:
                        n += 1
                        k += v["ti"] < min(420, need(v["scale"]))
            if n:
                print("  %-4s %-4s %-17s games %3d samples %5d  ti below the gate %5d (%.2f)" % (
                    p, c, "salvo by r250" if salvo else "no salvo by r250", ng, n, k, k / n))
print("\nC. top8 near losses by core destruction: W1 majority label, V connected by r30")
g = [x for x in rows if x["pop"] == "top8" and cls(x) == "near" and not x["won"] and x["wc"] == "core_destroyed"]
maj = Counter()
for x in g:
    c = Counter(v["lab"]["main"] for k, v in x["samples"].items() if int(k) <= 100)
    maj[c.most_common(1)[0][0] if c else None] += 1
print("  n %d  majority %s  V conn <= r30: %d  ended <= r250: %d" % (len(g), dict(maj), sum(1 for x in g if x["v_conn1"] is not None and x["v_conn1"] <= 30), sum(1 for x in g if x["rounds"] <= 251)))
print("  by map:", dict(Counter(x["map"] for x in g)), " by opponent:", dict(Counter(x["opp"] for x in g)))
