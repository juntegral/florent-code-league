"""v91: repeated enemy-structure tiles on our half, per (map, our seat), from ext91.py's extract.
For each tile: losses / wins with an enemy structure born there by R1 (kind, team), distinct matches, earliest and median
birth round, how often a harmful event of ours followed (ext91 N rounds, its reach), and whether our own buildings stood
there on the server (any game of that map / seat, born <= 400) -> excluded as a claim tile.
  python3 -I tiles91.py EXT [K_MATCH=3] [R1=200] [--json OUT] [--hist]"""
import collections
import json
import statistics
import sys

a = [x for x in sys.argv[1:] if not x.startswith("--")]
EXT = a[0]
K = int(a[1]) if len(a) > 1 else 3
R1 = int(a[2]) if len(a) > 2 else 200
OUT = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
G = [json.loads(l) for l in open(EXT)]
G = [g for g in G if "err" not in g]
OPP = {"TF": "TF", "Clankers": "CLK", "Coreflood": "CFD", "Merch Trader": "MER", "Fable Maximus": "FAB", "Pantheon": "PAN",
       "O(1)": "O1", "Cookie SE": "COO"}

cells = collections.defaultdict(list)
for g in G:
    cells[(g["map"], g["seat"])].append(g)

hist = collections.Counter()
out = {}
for (m, s), gs in sorted(cells.items()):
    nl = sum(1 for g in gs if not g["uswin"])
    ours = collections.Counter()
    for g in gs:
        for t in g["ours"]:
            ours[t] += 1
    T = collections.defaultdict(lambda: {"L": set(), "W": set(), "Lm": set(), "opp": collections.Counter(), "kind": collections.Counter(),
                                         "born": [], "harm": 0, "n": 0, "shots": 0, "core": 0})
    for g in gs:
        mid = g["gid"].split("_game_")[0]
        seen = set()
        for (k, x, y, b, dd, shots, harm, cd) in g["estr"]:
            if b > R1 or k == "mine":
                continue
            t = "%d,%d" % (x, y)
            d = T[t]
            d["n"] += 1
            d["kind"][k] += 1
            d["shots"] += shots
            d["core"] += cd
            if harm or cd:
                d["harm"] += 1
            if t in seen:
                continue
            seen.add(t)
            d["born"].append(b)
            if g["uswin"]:
                d["W"].add(g["gid"])
            else:
                d["L"].add(g["gid"])
                d["Lm"].add(mid)
                d["opp"][OPP.get(g["opp"], g["opp"])] += 1
    rows = []
    for t, d in T.items():
        hist[len(d["Lm"])] += 1
        if len(d["Lm"]) < K:
            continue
        rows.append({"tile": [int(v) for v in t.split(",")], "loss_games": len(d["L"]), "loss_matches": len(d["Lm"]),
                     "win_games": len(d["W"]), "opp": dict(d["opp"]), "kind": dict(d["kind"]),
                     "born_min": min(d["born"]), "born_med": int(statistics.median(d["born"])),
                     "harm_frac": round(d["harm"] / max(1, d["n"]), 2), "shots": d["shots"], "core_dmg": d["core"],
                     "ours_games": ours.get(t, 0)})
    rows.sort(key=lambda r: (-r["loss_matches"], -r["loss_games"], r["born_min"]))
    out["%s_%s" % (m, s)] = {"map": m, "seat": s, "core": gs[0]["ucore"], "games": len(gs), "losses": nl,
                             "loss_matches": len({g["gid"].split("_game_")[0] for g in gs if not g["uswin"]}), "tiles": rows}

if "--hist" in sys.argv:
    print("distinct loss matches per (map, seat, tile) with an enemy structure by r%d:" % R1, sorted(hist.items()))
for key, c in out.items():
    free = [r for r in c["tiles"] if r["ours_games"] == 0]
    print("%-14s core %-8s games %3d losses %3d (%2d matches)  tiles>=%d matches: %2d  (free of our buildings: %d)" % (
        key, "%d,%d" % tuple(c["core"]), c["games"], c["losses"], c["loss_matches"], K, len(c["tiles"]), len(free)))
    for r in c["tiles"][:12]:
        print("    %-7s Lm %2d Lg %3d Wg %3d born %3d/%3d harm %.2f core %3d ours %3d %s %s" % (
            "%d,%d" % tuple(r["tile"]), r["loss_matches"], r["loss_games"], r["win_games"], r["born_min"], r["born_med"],
            r["harm_frac"], r["core_dmg"], r["ours_games"], dict(r["kind"]), dict(r["opp"])))
if OUT:
    json.dump({"k_matches": K, "r1": R1, "cells": out}, open(OUT, "w"), indent=1)
