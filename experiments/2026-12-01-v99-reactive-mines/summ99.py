#!/usr/bin/env python3
"""Summary of run99.py results in us-W/L terms (docs/build-v99-reactive-mines-2026-12-01.md 4).

Usage: python3 -I summ99.py RES.jsonl [RES2.jsonl ...]
Per cell (opponent, map, seat) and arm: wins / games, mean counts per game (our mines placed, enemy builders our mines
killed, mines.react lay / kill marks, our harvesters / conveyors destroyed), mean Ti us / them; the paired flips of each
arm against v75 (same cell and seed: L->W, W->L) and the games identical to v75 (winner, rounds, both Ti). Puppets: v75's
wins (every puppet comes from a server loss, so a v75 loss reproduces the server winner). Errors: Tracebacks, TLE,
puppet errors, failed runs."""
import json
import sys
from collections import defaultdict

rows = [json.loads(line) for p in sys.argv[1:] for line in open(p)]
fail = [r for r in rows if r.get("fail")]
rows = [r for r in rows if not r.get("fail")]
by = defaultdict(dict)
for r in rows:
    by[(r["opp"], r["map"], r["seat"])].setdefault(r["us"], {})[r["seed"]] = r
arms = sorted({r["us"] for r in rows})
K = ("mines", "mine_kills", "rm_lay", "rm_kill", "harv_lost", "conv_lost")
print("cell | arm W/g | mines kills lay rmkill harvL convL | Ti us/them | flips vs v75 (L>W W>L same)")
tot = defaultdict(lambda: [0, 0, 0, 0])
for cell in sorted(by):
    d = by[cell]
    base = d.get("v75", {})
    for a in arms:
        g = d.get(a)
        if not g:
            continue
        n = len(g)
        w = sum(x["us_w"] for x in g.values())
        m = [sum(x.get(k, 0) for x in g.values()) / n for k in K]
        ti = (sum(x["us_ti"] or 0 for x in g.values()) / n, sum(x["op_ti"] or 0 for x in g.values()) / n)
        fl = ""
        if a != "v75":
            lw = wl = same = 0
            for s, x in g.items():
                b = base.get(s)
                if b is None:
                    continue
                lw += (not b["us_w"]) and x["us_w"]
                wl += b["us_w"] and not x["us_w"]
                same += (b["us_w"], b["turns"], b["us_ti"], b["op_ti"]) == (x["us_w"], x["turns"], x["us_ti"], x["op_ti"])
            fl = "%d %d %d/%d" % (lw, wl, same, sum(1 for s in g if s in base))
            t = tot[a]
            t[0] += lw
            t[1] += wl
            t[2] += same
            t[3] += sum(1 for s in g if s in base)
        print("%s %s %s | %s %d/%d | %s | %.0f/%.0f | %s  seeds %s" % (cell[0], cell[1], cell[2], a, w, n,
              " ".join("%.1f" % v for v in m), ti[0], ti[1], fl, "".join("W" if g[s]["us_w"] else "L" for s in sorted(g))))
print("totals vs v75 (L>W, W>L, same, paired):", {a: tot[a] for a in tot})
print("errors: tb %d tle %d pup_err %d decode %d failed runs %d" % (
    sum(r.get("tb", 0) for r in rows), sum(r.get("tle", 0) for r in rows), sum(r.get("pup_err", 0) for r in rows),
    sum(1 for r in rows if r.get("decode")), len(fail)))
