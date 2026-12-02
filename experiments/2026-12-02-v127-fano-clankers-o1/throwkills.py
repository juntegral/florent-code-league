#!/usr/bin/env python3
"""Do opponents get thrown by our launchers onto our mines on the server? All maps, games since MINV with a replay:
enemy builders that died in the round a mine of ours went off on their last tile, split 'thrown' (the tile before
was not orthogonally adjacent) / 'walked'. python3 -I throwkills.py REPLAYDIR MINV OPP [OPP...]"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

rep, minv = sys.argv[1], int(sys.argv[2])
opps = sys.argv[3:]
seen = set()
tot = {o: Counter() for o in opps}
for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl")):
    r = json.loads(l)
    if (r.get("version") or 0) < minv or r.get("opp") not in opps or "result" not in r or r["gid"] in seen:
        continue
    seen.add(r["gid"])
    p = os.path.join(rep, r["gid"] + ".replay26")
    if not os.path.exists(p):
        continue
    d = D.decode(p, with_entities=True)
    us = r["seat"]
    th = "B" if us == "A" else "A"
    mev = {(e[0], e[4], e[5]) for e in d["events"] if e[1] == "mine"}
    c = tot[r["opp"]]
    c["games"] += 1
    for lt in d["lifetimes"]:
        if lt["team"] != th or lt["kind"] != "builder_bot" or lt["died"] is None:
            continue
        t, x, y = lt["died"], lt["last_x"], lt["last_y"]
        if (t, x, y) not in mev and (t - 1, x, y) not in mev:
            continue
        path = [(lt["born"], lt["x"], lt["y"])] + [tuple(q) for q in lt.get("path", [])]
        prev = [q for q in path if (q[1], q[2]) != (x, y)]
        pv = prev[-1] if prev else None
        if pv is not None and abs(pv[1] - x) + abs(pv[2] - y) == 1:
            c["walked"] += 1
        else:
            c["thrown"] += 1
for o in opps:
    print(o, dict(tot[o]))
