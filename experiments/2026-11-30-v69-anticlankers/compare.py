#!/usr/bin/env python3
"""Pair NEW and BASE arms of run69.py results by (map, our seat, opponent, seed): W/L, turns, our Ti, and the plan's
on / off rounds of NEW. Prints the games whose result changed, then per opponent the totals and how often the plan was on.
  python3 -I compare.py NEW BASE RES.jsonl..."""
import json
import sys
from collections import defaultdict

new, base = sys.argv[1], sys.argv[2]
rows = [json.loads(l) for f in sys.argv[3:] for l in open(f) if l.strip()]
G = {}
for r in rows:
    for us in "AB":
        th = "B" if us == "A" else "A"
        me, opp = r[us].split("/")[-1], r[th].split("/")[-1]
        if me in (new, base):
            G[(me, r["map"], us, opp, r["seed"])] = (r.get("winner") == us, r.get("turns"), r.get("cond"),
                                                       r.get("ti" + us), r.get("m" + us, {}), r.get("fin" + us))
tot = defaultdict(lambda: [0, 0, 0, 0, 0, 0, 0])
for (me, m, us, opp, s), nv in sorted(G.items()):
    if me != new or (base, m, us, opp, s) not in G:
        continue
    bv = G[(base, m, us, opp, s)]
    mk = nv[4]
    on, off = mk.get("tl.plan on"), mk.get("tl.plan off")
    k = tot[opp]
    k[0] += 1
    k[1] += nv[0]
    k[2] += bv[0]
    k[3] += on is not None
    k[4] += on is not None and off is None
    k[5] += nv[0] and nv[2] == "core_destroyed"
    k[6] += bv[0] and bv[2] == "core_destroyed"
    tag = "same" if (nv[0], nv[1], nv[3]) == (bv[0], bv[1], bv[3]) else ("FLIP+" if nv[0] > bv[0] else
                                                                       ("FLIP-" if nv[0] < bv[0] else "diff"))
    if tag != "same":
        print("%-6s %-10s %s vs %-6s s%s new %s r%s %s ti%s fin%s | base %s r%s %s ti%s fin%s | plan on %s off %s" % (
            tag, m, us, opp, s, "W" if nv[0] else "L", nv[1], nv[2], nv[3], nv[5], "W" if bv[0] else "L", bv[1], bv[2],
            bv[3], bv[5], on, off))
for opp, (n, w, bw, on, stay, kn, kb) in sorted(tot.items()):
    print("TOTAL vs %-6s n=%d new %d W (%d core kills) base %d W (%d) | plan on in %d games, still on at the end %d" % (
        opp, n, w, kn, bw, kb, on, stay))
