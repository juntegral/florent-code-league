#!/usr/bin/env python3
"""Table of srv141.jsonl: python3 -I sum_srv141.py srv141.jsonl  (opponent groups TF / Clankers / others)."""
import json
import statistics
import sys

G = {}
for line in open(sys.argv[1]):
    g = json.loads(line)
    if "err" in g:
        continue
    o = g["opp"] if g["opp"] in ("TF", "Clankers") else "others"
    k = (o, g["map"], g["seat"])
    G.setdefault(k, []).append(g)
print("| opp map seat | games (our L) | counter pairs | posted healer | delay after S median | raider within 4 | T tile free | "
      "all three | enemy heals on S / pair | S died (of pairs) | R died (of pairs) |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for k in sorted(G):
    gs = G[k]
    P = [p for g in gs for p in g["pairs"]]
    po = [p for p in P if "posted" in p]
    dl = [p["delay"] for p in po]
    nr = sum(1 for p in po if p.get("near"))
    tl = sum(1 for p in po if p.get("tile"))
    both = sum(1 for p in po if p.get("near") and p.get("tile"))
    print("| %s %s %s | %d (%d) | %d | %d | %s | %d | %d | %d | %.1f | %d | %d |" % (
        k[0], k[1], k[2], len(gs), sum(1 for g in gs if g["result"] == 0.0), len(P), len(po),
        "%d" % statistics.median(dl) if dl else "-", nr, tl, both,
        sum(p["heals"] for p in P) / max(1, len(P)), sum(1 for p in P if p["s_died"] is not None),
        sum(1 for p in P if p["r_died"] is not None)))
