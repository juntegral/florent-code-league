#!/usr/bin/env python3
"""Pair table for run134 results (our seat's view).  python3 -I sum134.py RES.jsonl [RES ...] [--arm W1] [--base v75]
Per (opponent, map, seat): pairs, base / arm wins, L->W and W->L seeds, identical pairs (same winner, turns and both Ti),
and the v134 numbers base -> arm (means over the pairs): the enemy sentinel on the pocket tile - games with one, its
first life in rounds (died - born; alive to the end counts to the game's last turn) -, its shots on my core, my Ti
collected at r100, the walker's spawn count and its spikes; then totals, tracebacks, timeouts, failures."""
import collections
import json
import sys

args = sys.argv[1:]
arm = args[args.index("--arm") + 1] if "--arm" in args else "W1"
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


def life(d):
    v = d.get("v134", {})
    ls = v.get("T_lives") or []
    if not ls:
        return None
    b, e = ls[0]
    return (e if e is not None else d["turns"]) - b


def fmt(xs):
    xs = [x for x in xs if x is not None]
    return "%.0f" % (sum(xs) / len(xs)) if xs else "-"


cells = collections.defaultdict(list)
for (u, o, m, s, sd), d in rows.items():
    if u == arm and (base, o, m, s, sd) in rows:
        cells[(o, m, s)].append((sd, rows[(base, o, m, s, sd)], d))
print("| opponent | map seat | pairs | base W | arm W | L->W | W->L | identical | (7,10) sentinel games / life | "
      "its shots on core | Ti r100 | walker spawned / spikes |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|")
tot = collections.Counter()
for (o, m, s), lst in sorted(cells.items()):
    lst.sort(key=lambda z: z[0])
    bw = sum(1 for _, b, a in lst if b["us_w"])
    aw = sum(1 for _, b, a in lst if a["us_w"])
    lw = [sd for sd, b, a in lst if not b["us_w"] and a["us_w"]]
    wl = [sd for sd, b, a in lst if b["us_w"] and not a["us_w"]]
    same = sum(1 for _, b, a in lst if all(b.get(k) == a.get(k) for k in ("us_w", "turns", "us_ti", "op_ti")))
    n = len(lst)
    sg = lambda i: sum(1 for z in lst if z[i].get("v134", {}).get("T_lives"))  # noqa: E731
    sp = sum(1 for _, b, a in lst if any(x.startswith("spawn") for x in a.get("v134", {}).get("marks", [])))
    nsp = sum(sum(1 for x in a.get("v134", {}).get("marks", []) if x.startswith("spike")) for _, b, a in lst)
    print("| %s | %s %s | %d | %d | %d | %s | %s | %d | %d / %s -> %d / %s | %s -> %s | %s -> %s | %d / %d |" % (
        o, m, s, n, bw, aw, ",".join(map(str, lw)) or "-", ",".join(map(str, wl)) or "-", same,
        sg(1), fmt([life(b) for _, b, a in lst]), sg(2), fmt([life(a) for _, b, a in lst]),
        fmt([b.get("v134", {}).get("T_shots_core") for _, b, a in lst]),
        fmt([a.get("v134", {}).get("T_shots_core") for _, b, a in lst]),
        fmt([b.get("v134", {}).get("ti100") for _, b, a in lst]), fmt([a.get("v134", {}).get("ti100") for _, b, a in lst]),
        sp, nsp))
    tot.update({"pairs": n, "bw": bw, "aw": aw, "lw": len(lw), "wl": len(wl), "same": same, "spawn": sp})
print()
print("total pairs %(pairs)d, base W %(bw)d, arm W %(aw)d, L->W %(lw)d, W->L %(wl)d, identical %(same)d, "
      "walker spawned %(spawn)d" % tot)
tb = sum(d.get("tb", 0) for d in rows.values())
tle = sum(d.get("tle", 0) for d in rows.values())
pe = sum(d.get("pup_err", 0) for d in rows.values())
print("tracebacks %d, our timeouts %d, puppet errors %d, failed runs %d" % (tb, tle, pe, len(bad)))
