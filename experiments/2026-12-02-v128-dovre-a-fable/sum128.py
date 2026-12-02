#!/usr/bin/env python3
"""v128 results in our seat's terms. Per game line: arm, opponent, seed, us W/L, turns, Ti us/them, enemy sentinels by my
core (count, first round), my core's first damage, marks. With --pair BASE ARM: paired by (opp, map, seat, seed):
W->L / L->W / identical (winner, turns and both Ti equal) counts per opponent.
  python3 -I sum128.py RES.jsonl [RES2.jsonl ...] [--pair BASE ARM] [--lines]"""
import json
import sys
from collections import defaultdict

args = sys.argv[1:]
pair = None
if "--pair" in args:
    i = args.index("--pair")
    pair = (args[i + 1], args[i + 2])
    args = args[:i] + args[i + 3:]
lines = "--lines" in args
files = [a for a in args if not a.startswith("--")]
rows = []
for f in files:
    for ln in open(f):
        rows.append(json.loads(ln))
bad = [d for d in rows if d.get("fail") or d.get("tb") or d.get("tle") or d.get("pup_err")]
print("games", len(rows), "fail/traceback/tle/pup_err", len(bad), [(d["us"], d["opp"], d["seed"]) for d in bad][:8])


def mk(d):
    m = d.get("mk128") or {}
    return " ".join("%s=%s@%s" % (k.split(" ")[0][:4] + "." + k.split(" ")[1], v, m.get(k + "_r"))
                    for k, v in sorted(m.items()) if not k.endswith("_r"))


if lines:
    for d in sorted(rows, key=lambda d: (d["opp"], d["map"], d["seat"], d["us"], d["seed"])):
        print("%-8s %-22s %s%s s%-2d %s r%-4s Ti %5s/%-5s esen %s hit %s %s" % (
            d["us"], d["opp"], d["map"], d["seat"], d["seed"], "W" if d.get("us_w") else "L", d.get("turns"),
            d.get("us_ti"), d.get("op_ti"), d.get("esen"), d.get("hit"), "hp340 %s ek %s " % (d.get("hp340"), d.get("ekill340")) + mk(d)))
if pair:
    B, A = pair
    idx = {}
    for d in rows:
        idx[(d["us"], d["opp"], d["map"], d["seat"], d["seed"])] = d
    agg = defaultdict(lambda: [0, 0, 0, 0, 0, 0])   # n, baseW, armW, W->L, L->W, identical
    for (us, opp, m, seat, seed), b in sorted(idx.items()):
        if us != B:
            continue
        a = idx.get((A, opp, m, seat, seed))
        if a is None:
            continue
        g = agg[(opp, m, seat)]
        g[0] += 1
        g[1] += bool(b.get("us_w"))
        g[2] += bool(a.get("us_w"))
        g[3] += bool(b.get("us_w")) and not a.get("us_w")
        g[4] += (not b.get("us_w")) and bool(a.get("us_w"))
        g[5] += all(b.get(k) == a.get(k) for k in ("us_w", "turns", "us_ti", "op_ti"))
    tot = [0] * 6
    print("%-24s %-14s %3s %6s %6s %4s %4s %5s" % ("opp", "cell", "n", B + "W", A + "W", "W>L", "L>W", "same"))
    for k, g in sorted(agg.items()):
        print("%-24s %-14s %3d %6d %6d %4d %4d %5d" % (k[0], k[1] + k[2], *g))
        tot = [x + y for x, y in zip(tot, g)]
    print("%-24s %-14s %3d %6d %6d %4d %4d %5d" % ("TOTAL", "", *tot))
