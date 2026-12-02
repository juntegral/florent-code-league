#!/usr/bin/env python3
"""Pair table for run129 results (our seat's view).  python3 -I sum129.py RES.jsonl [RES ...] [--arm ARM] [--base v75]
Per (opponent, seat): pairs, base wins, arm wins, L->W seeds, W->L seeds, identical pairs (same winner, turns and both
Ti), mean Ti us/them base -> arm, the pocket throw count in the arm games; then totals, tracebacks, timeouts, failures."""
import collections
import json
import sys

args = sys.argv[1:]
arm = args[args.index("--arm") + 1] if "--arm" in args else "QA+QB"
base = args[args.index("--base") + 1] if "--base" in args else "v75"
files = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in ("--arm", "--base"))]
rows = {}
bad = []
for f in files:
    for line in open(f):
        d = json.loads(line)
        if d.get("fail"):
            bad.append(d)
            continue
        rows[(d["us"], d["opp"], d["map"], d["seat"], int(d["seed"]))] = d
cells = collections.defaultdict(list)
for (u, o, m, s, sd), d in rows.items():
    if u == arm and (base, o, m, s, sd) in rows:
        cells[(o, m, s)].append((sd, rows[(base, o, m, s, sd)], d))
print("| opponent | map seat | pairs | base W | arm W | L->W | W->L | identical | Ti us/them base -> arm | thrown |")
print("|---|---|---|---|---|---|---|---|---|---|")
tot = collections.Counter()
for (o, m, s), lst in sorted(cells.items()):
    lst.sort(key=lambda z: z[0])
    bw = sum(1 for _, b, a in lst if b["us_w"])
    aw = sum(1 for _, b, a in lst if a["us_w"])
    lw = [sd for sd, b, a in lst if not b["us_w"] and a["us_w"]]
    wl = [sd for sd, b, a in lst if b["us_w"] and not a["us_w"]]
    same = sum(1 for _, b, a in lst if all(b.get(k) == a.get(k) for k in ("us_w", "turns", "us_ti", "op_ti")))
    n = len(lst)
    mu = lambda k, i: sum((z[i].get(k) or 0) for z in lst) // n  # noqa: E731
    th = sum(1 for _, b, a in lst if a.get("pocket", {}).get("throw"))
    print("| %s | %s %s | %d | %d | %d | %s | %s | %d | %d/%d -> %d/%d | %d |" % (
        o, m, s, n, bw, aw, ",".join(map(str, lw)) or "-", ",".join(map(str, wl)) or "-", same,
        mu("us_ti", 1), mu("op_ti", 1), mu("us_ti", 2), mu("op_ti", 2), th))
    tot.update({"pairs": n, "bw": bw, "aw": aw, "lw": len(lw), "wl": len(wl), "same": same, "thrown": th})
print()
print("total pairs %(pairs)d, base W %(bw)d, arm W %(aw)d, L->W %(lw)d, W->L %(wl)d, identical %(same)d, thrown %(thrown)d" % tot)
tb = sum(d.get("tb", 0) for d in rows.values())
tle = sum(d.get("tle", 0) for d in rows.values())
pe = sum(d.get("pup_err", 0) for d in rows.values())
print("tracebacks %d, our timeouts %d, puppet errors %d, failed runs %d" % (tb, tle, pe, len(bad)))
