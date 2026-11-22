#!/usr/bin/env python3
"""Tables from avoid_cover_games.jsonl (no replay opened). For each game and sampled round (10, 20, ... <= 300):
'ti0' = no titanium ore open under chain.avoid (perfect knowledge) while the map has some open without it; 'v0' the same
for voltium; 'all8' = every passable entrance tile in reach of a live enemy spike; 'half' = at most half the ores of the
no-avoid count open. Counts games with such a round (by r100 / by r300) and the share of sampled rounds.
  python3 -I experiments/2026-11-22-selection-5/review/avoid_tables.py > experiments/2026-11-22-selection-5/review/avoid_tables.txt"""
import json
import os
import statistics
HERE = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(os.path.join(HERE, "avoid_cover_games.jsonl"))]
print("$ python3 -I experiments/2026-11-22-selection-5/review/avoid_tables.py")


def flags(g, s):
    return {"ti0": g["base_ti"] > 0 and s["ti"] == 0, "v0": g["base_v"] > 0 and s["v"] == 0,
            "both0": (s["ti"] + s["v"]) == 0 and g["base_ti"] + g["base_v"] > 0,
            "all8": g["n_ent"] > 0 and s["ent_cov"] >= g["n_ent"],
            "half": (s["ti"] + s["v"]) * 2 <= (g["base_ti"] + g["base_v"])}


print("%-26s %5s | %-24s %-24s %-24s %-24s %-24s" % ("group", "games", "ti0 g<=100/g<=300/rnd%", "v0", "both0", "all8", "half"))
for pop in ("band", "top8"):
    for cur in (False, True):
        for won in (None, True, False):
            X = [g for g in R if g["pop"] == pop and (not cur or g["tag"] in ("v11", "v4d")) and (won is None or g["won"] == won)]
            if not X:
                continue
            cells = []
            for k in ("ti0", "v0", "both0", "all8", "half"):
                g100 = sum(1 for g in X if any(flags(g, s)[k] for s in g["samples"] if s["r"] <= 100))
                g300 = sum(1 for g in X if any(flags(g, s)[k] for s in g["samples"]))
                ns = sum(len(g["samples"]) for g in X)
                nk = sum(1 for g in X for s in g["samples"] if flags(g, s)[k])
                cells.append("%3d/%3d/%5.1f%%" % (g100, g300, 100.0 * nk / ns if ns else 0))
            print("%-26s %5d | %-24s %-24s %-24s %-24s %-24s" % ("%s%s %s" % (pop, " cur" if cur else " all",
                  {None: "any", True: "won", False: "lost"}[won]), len(X), *cells))
print("\n== won games with a ti0 / v0 / both0 round (any tag): first such round, opponent, map, end round")
for g in R:
    if not g["won"]:
        continue
    for k in ("both0", "ti0", "v0"):
        rs = [s["r"] for s in g["samples"] if flags(g, s)[k]]
        if rs:
            print("  %-4s %-4s %-22s %-9s %-6s first r%-4d rounds %d of %d sampled" % (g["pop"], g["tag"], g["opp"][:22], g["map"], k,
                  rs[0], len(rs), len(g["samples"])))
            break
print("\n== by opponent (current policy): games with a both0 round by r100")
for pop in ("band", "top8"):
    X = [g for g in R if g["pop"] == pop and g["tag"] in ("v11", "v4d")]
    for o in sorted(set(g["opp"] for g in X)):
        Y = [g for g in X if g["opp"] == o]
        n = sum(1 for g in Y if any(flags(g, s)["both0"] for s in g["samples"] if s["r"] <= 100))
        m = sum(1 for g in Y if any(flags(g, s)["v0"] for s in g["samples"] if s["r"] <= 100))
        print("  %-5s %-22s games %3d | both0 by r100 %3d | v0 by r100 %3d" % (pop, o, len(Y), n, m))
print("EXIT lines: none")
