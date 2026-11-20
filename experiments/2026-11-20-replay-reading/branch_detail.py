#!/usr/bin/env python3
"""Per branch of branch_check.py (replays in the scratch work folder): the round our plan reached GO, our connected
harvesters round by round over the window, titanium harvesters connected, and our heal / attack / turret actions.
Usage: python3 -I experiments/2026-11-20-replay-reading/branch_detail.py   (after branch_check.py)"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rr  # noqa: E402

WORK = os.path.join(rr.SCR, "replay-reading", "branch")
sel = {g["label"]: g for g in rr.selection()}
seen = set()
for l in open(os.path.join(rr.HERE, "branch_check.jsonl")):
    b = json.loads(l)
    key = (b["label"], b["R"], b["alt"])
    if key in seen:
        continue
    seen.add(key)
    g = sel[b["label"]]
    R = b["R"]
    p = os.path.join(WORK, g["gid"], "R%d" % R, b["alt"] + ".replay26")
    s = rr.series_path(p, g)
    end = min(R + 25, s["turns"] - 1)
    rows = s["rows"][R:end + 1]
    go = rr.first(s["rows"][:end + 1], lambda o: (o["phase"] or 0) >= 1)
    D = rr.decode.decode(p)
    us = g["us"]
    acts = {"heal": 0, "attack": 0, "turret": 0}
    for e in D["events"]:
        if R < e[0] <= end:
            if e[1] in ("heal", "attack") and e[3] == us:
                acts[e[1]] += 1
            elif e[1] == "place" and e[3] == us and e[4] in ("spike", "gunner", "sentinel"):
                acts["turret"] += 1
    print("%s R=%d %-13s GO round %-4s | conn r%d..r%d: %s | conn_ti at the end %d, conn_v %d | our heals %d attacks %d turrets %d" % (
        b["label"], R, b["alt"], go, R, end, "".join(str(min(9, o["us"]["conn"])) for o in rows), rows[-1]["us"]["conn_ti"],
        rows[-1]["us"]["conn_v"], acts["heal"], acts["attack"], acts["turret"]))
