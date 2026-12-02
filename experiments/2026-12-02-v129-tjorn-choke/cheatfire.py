#!/usr/bin/env python3
"""Server tjorn games vs TF (decoded by scan_tj.py into DECDIR): what the enemy sentinel on the pocket tile ((7,10) for
our seat A, (14,10) for seat B) did - its life, shots and their targets (our core / builder / building), and the round
and Ti collected of ours at r100.  python3 -I cheatfire.py ROOT DECDIR"""
import collections
import json
import os
import sys

ROOT, DEC = sys.argv[1], sys.argv[2]
T = {"A": (7, 10), "B": (14, 10)}
rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops/scoreboard_rows.jsonl"))]
for r in sorted((r for r in rows if r.get("map") == "tjorn" and r.get("opp") == "TF" and (r.get("ver") or 0) >= 76),
                key=lambda r: (r["seat"], r["ver"])):
    p = os.path.join(DEC, r["gid"] + ".json")
    if not os.path.exists(p):
        continue
    d = json.load(open(p))
    us = r["seat"]
    en = "B" if us == "A" else "A"
    t = T[us]
    core = {(c["pos"][0] + i, c["pos"][1] + k) for c in d["header"]["cores"] if c["team"] == us for i in (0, 1) for k in (0, 1)}
    occ = {}
    for l in d["lifetimes"]:
        if l["team"] == us and l["kind"] != "core":
            occ.setdefault((l["x"], l["y"]), []).append((l["born"], l["died"] if l["died"] is not None else 10 ** 6, l["kind"]))
    lives = [(l["born"], l["died"]) for l in d["lifetimes"] if l["team"] == en and l["kind"] == "sentinel" and (l["x"], l["y"]) == t]
    shots = collections.Counter()
    for e in d["events"]:
        if e[1] == "fire" and e[2] == en and e[3] == "sentinel" and (e[4], e[5]) == t:
            q = (e[6], e[7])
            if q in core:
                shots["core"] += 1
            else:
                k = [kk for b, dd, kk in occ.get(q, []) if b <= e[0] <= dd]
                shots[k[0] if k else "other"] += 1
    ti100 = d["rounds"][100][us]["titanium_collected"] if len(d["rounds"]) > 100 else None
    print("%s g%s us %s v%s %s r%s | sentinel %s lives %s | shots %s | our Ti collected r100 %s" % (
        r["gid"][:8], r["gid"][-1], us, r["ver"], "W" if r["result"] else "L", r["rounds"], t, lives, dict(shots), ti100))
