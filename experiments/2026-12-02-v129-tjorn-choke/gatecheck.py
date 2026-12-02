#!/usr/bin/env python3
"""Would the v129 gate have opened in the server tjorn A games? For each decoded game (DECDIR, from scan_tj.py) of our
seat A: (1) the first round <= 5 at which one of our race builders (born r0-r3) stood within r2 20 (builder vision) of an
enemy builder (positions at the end of the round before: the race builder looks at the start of its turn) - the round
it writes S_CTRL DROP; (2) the enemy builders within r2 26 of the launcher tile (5,13) at the end of r5 (the launcher
looks at r6; enemy builders born before r5 act before it). Gate drop_unseen open = (1) by r5 and (2) empty.
  python3 -I gatecheck.py ROOT DECDIR [OPP ...]"""
import json
import os
import sys

ROOT, DEC = sys.argv[1], sys.argv[2]
opps = set(sys.argv[3:]) or {"TF", "Fable Maximus", "O(1)", "Clankers"}
L = (5, 13)


def pos_at(l, r):
    """Tile of a unit at the end of round r (None before birth / after death)."""
    if l["born"] > r or (l["died"] is not None and l["died"] <= r):
        return None
    p = (l["x"], l["y"])
    for rr, x, y in l.get("path", []):
        if rr > r:
            break
        p = (x, y)
    return p


rows = [json.loads(x) for x in open(os.path.join(ROOT, "ops/scoreboard_rows.jsonl"))]
for r in sorted((r for r in rows if r.get("map") == "tjorn" and r.get("seat") == "A" and r.get("opp") in opps
                 and (r.get("ver") or 0) >= 76), key=lambda r: (r["opp"], r["ver"])):
    p = os.path.join(DEC, r["gid"] + ".json")
    if not os.path.exists(p):
        continue
    d = json.load(open(p))
    ours = [l for l in d["lifetimes"] if l["team"] == "A" and l["kind"] == "builder_bot" and l["born"] <= 3]
    ens = [l for l in d["lifetimes"] if l["team"] == "B" and l["kind"] == "builder_bot"]
    drop = None
    for rd in range(1, 6):
        for o in ours:
            a = pos_at(o, rd - 1)
            if a is None or o["born"] >= rd:
                continue
            for e in ens:
                b = pos_at(e, rd - 1)
                if b is not None and (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 <= 20:
                    drop = rd
                    break
            if drop:
                break
        if drop:
            break
    seen = [pos_at(e, 5) for e in ens if pos_at(e, 5) is not None
            and (pos_at(e, 5)[0] - L[0]) ** 2 + (pos_at(e, 5)[1] - L[1]) ** 2 <= 26]
    print("%s g%s %-14s v%s %s drop_r=%s launcher_sees=%s -> gate %s" % (
        r["gid"][:8], r["gid"][-1], r["opp"][:14], r["ver"], "W" if r["result"] else "L", drop, seen,
        "OPEN" if drop and not seen else "shut"))
