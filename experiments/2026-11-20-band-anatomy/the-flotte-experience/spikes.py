#!/usr/bin/env python3
"""Enemy spikes against our economy: per game, enemy spike placements (round, Chebyshev distance to our core) and our
buildings/builders killed by enemy spikes (losstag metrics), with our titanium collected at r50/r100/r200 vs theirs.
Usage: python3 -I spikes.py games.json anatomy.json"""
import json, sys
G = json.load(open(sys.argv[1]))["games"]; A = {a["id"]: a for a in json.load(open(sys.argv[2]))}
for g in G:
    L = json.load(open("losstag/%s.json" % g["id"])); m = L["metrics"]; s = m["sides"]
    a = A[g["id"]]
    k = s["us"]["killed_by_spike"]; tot = sum(k.values())
    print("%-24s %s spike_kills_us=%2d %s kill_rounds=%s | e_spikes(r,d_our_core)=%s | ti us %s them %s tags=%s" % (
        g["id"], "W" if g["won"] else "L", tot, k, s["us"]["spike_kill_rounds"][:12],
        [(x["r"], x["dist_our_core"]) for x in a["e_spikes"]][:10], s["us"]["ti_collected"], s["them"]["ti_collected"],
        [t["tag"] for t in L["tags"]]))
