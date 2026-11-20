#!/usr/bin/env python3
"""Summarise graphfeat series per game: firsts, peak connected harvesters, connected harvesters / our spawn-ring cover
at siege start and every 20 rounds. Usage: python3 -I graphsum.py games.json anatomy.json"""
import json, sys
G = json.load(open(sys.argv[1]))["games"]; A = {a["id"]: a for a in json.load(open(sys.argv[2]))}
for g in G:
    d = json.load(open("graphfeat/%s.json" % g["id"])); rows = d["rows"]; a = A[g["id"]]
    ss = a["siege_start"]
    def at(r):
        if r is None: return None
        c = [x for x in rows if x["r"] <= r]
        x = c[-1]; return {k: x[k] for k in ("r", "harv", "conn", "cut_cov", "top3_spike", "ring_cov", "share", "them_conn")}
    peak = max(x["conn"] for x in rows); tpeak = max(x["them_conn"] for x in rows)
    print("%-24s %s firsts=%s peak_conn us=%d them=%d | at_siege=%s" % (g["id"], "W" if g["won"] else "L",
          {k: v["round"] for k, v in d["firsts"].items() if v}, peak, tpeak, at(ss)))
    print("    conn(us/them) every 20: " + " ".join("%d:%d/%d" % (x["r"], x["conn"], x["them_conn"]) for x in rows if x["r"] % 20 == 0 and x["r"] <= 260))
