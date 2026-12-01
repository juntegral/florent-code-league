#!/usr/bin/env python3
"""v122 pair table from run122.py results (us terms): per (opponent, seat) base and arm W/L over the seeds both played,
flips L->W / W->L with the seeds, mean Ti collected us / them, the raider's back-and-forth (osc, r < 400), mine kills,
our harvesters lost, Tracebacks / TLE turns / puppet errors, and identical games (same winner, turns and Ti both sides).
  python3 -I sum122.py RES.jsonl [RES2.jsonl ...] [--base v75] [--arm m2]"""
import json
import sys
from collections import defaultdict


def main():
    av = sys.argv[1:]
    base = av[av.index("--base") + 1] if "--base" in av else "v75"
    arm = av[av.index("--arm") + 1] if "--arm" in av else "m2"
    files = [a for i, a in enumerate(av) if not a.startswith("--") and (i == 0 or av[i - 1] not in ("--base", "--arm"))]
    g = {}
    for f in files:
        for line in open(f):
            d = json.loads(line)
            g[(d["us"], d["opp"], d["map"], d["seat"], int(d["seed"]))] = d
    cells = defaultdict(list)
    for (us, opp, m, seat, seed), d in g.items():
        if us == base and (arm, opp, m, seat, seed) in g:
            cells[(opp, m, seat)].append((seed, d, g[(arm, opp, m, seat, seed)]))
    tot = defaultdict(int)
    print("| opponent | map seat | seeds | base W | arm W | L->W | W->L | same game | Ti us/them base | Ti us/them arm | osc base/arm | mine kills base/arm | harv lost base/arm | tb/tle/pup_err arm |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for k in sorted(cells):
        L = sorted(cells[k], key=lambda t: t[0])
        n = len(L)
        bw = sum(1 for _, b, a in L if b.get("us_w"))
        aw = sum(1 for _, b, a in L if a.get("us_w"))
        lw = [s for s, b, a in L if not b.get("us_w") and a.get("us_w")]
        wl = [s for s, b, a in L if b.get("us_w") and not a.get("us_w")]
        same = sum(1 for _, b, a in L if (b.get("us_w"), b.get("turns"), b.get("us_ti"), b.get("op_ti")) ==
                   (a.get("us_w"), a.get("turns"), a.get("us_ti"), a.get("op_ti")))

        def mean(key, which):
            v = [(t[1] if which == 0 else t[2]).get(key) or 0 for t in L]
            return sum(v) / max(1, len(v))
        err = sum((a.get("tb") or 0) for _, b, a in L), sum((a.get("tle") or 0) for _, b, a in L), \
            sum((a.get("pup_err") or 0) for _, b, a in L)
        errb = sum((b.get("tb") or 0) for _, b, a in L), sum((b.get("tle") or 0) for _, b, a in L)
        print("| %s | %s %s | %s | %d/%d | %d/%d | %s | %s | %d | %.0f/%.0f | %.0f/%.0f | %.0f/%.0f | %.1f/%.1f | %.1f/%.1f | %d/%d/%d (base %d/%d) |" % (
            k[0], k[1], k[2], ",".join(str(t[0]) for t in L), bw, n, aw, n, lw or "-", wl or "-", same,
            mean("us_ti", 0), mean("op_ti", 0), mean("us_ti", 1), mean("op_ti", 1), mean("osc", 0), mean("osc", 1),
            mean("mine_kills", 0), mean("mine_kills", 1), mean("harv_lost", 0), mean("harv_lost", 1),
            err[0], err[1], err[2], errb[0], errb[1]))
        tot["n"] += n
        tot["lw"] += len(lw)
        tot["wl"] += len(wl)
        tot["tb"] += err[0] + errb[0]
        tot["tle"] += err[1] + errb[1]
    print("\ntotal pairs %d, L->W %d, W->L %d, tracebacks %d, tle turns %d" % (tot["n"], tot["lw"], tot["wl"], tot["tb"],
                                                                               tot["tle"]))


if __name__ == "__main__":
    main()
