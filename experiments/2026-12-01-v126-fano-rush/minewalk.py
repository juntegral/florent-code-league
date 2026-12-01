#!/usr/bin/env python3
"""All maps: did an opponent's builder ever WALK onto one of our mines (vs being thrown onto it)? Per opponent: server
games since MINV with a replay, enemy builder deaths on our mines split walk / throw, attacks on our mines, and
steps that ended orthogonally beside a live mine of ours.  python3 -I minewalk.py REPLAYDIR MINV OPP [OPP...]"""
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
rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
seen = set()
tot = {o: Counter() for o in opps}
for r in rows:
    v = r.get("version") or 0
    if v < minv or "match_id" not in r or r.get("opp") not in opps:
        continue
    k = (r["match_id"], r["game"])
    if k in seen:
        continue
    seen.add(k)
    p = os.path.join(rep, "%s_game_%d.replay26" % k)
    if not os.path.exists(p):
        continue
    try:
        d = D.decode(p, with_entities=True)
    except Exception:
        continue
    us = r["seat"]
    th = "B" if us == "A" else "A"
    T = tot[r["opp"]]
    T["games"] += 1
    life = {l["id"]: l for l in d["lifetimes"]}
    mines = [l for l in d["lifetimes"] if l["team"] == us and l["kind"] == "mine"]
    T["our_mines"] += len(mines)
    for e in d["events"]:
        if e[1] == "mine":
            vic = life.get(e[3])
            if not vic or vic["team"] != th:
                continue
            path = [(vic["born"], vic["x"], vic["y"])] + [tuple(q) for q in vic.get("path", [])]
            last = [q for q in path if q[0] <= e[0]]
            prev = [q for q in last if (q[1], q[2]) != (e[4], e[5])]
            if prev and abs(prev[-1][1] - e[4]) + abs(prev[-1][2] - e[5]) == 1:
                T["walk_death"] += 1
                T["walk_death_maps"] += 0
                print("walk death", r["opp"], r["map"], us, k[0][:8], k[1], "r%d (%d,%d)" % (e[0], e[4], e[5]))
            else:
                T["throw_death"] += 1
        elif e[1] == "attack" and e[3] == th:
            for m in mines:
                if (m["x"], m["y"]) == (e[6], e[7]) and m["born"] <= e[0] and (m["died"] is None or m["died"] >= e[0]):
                    T["mine_attacked"] += 1
                    break
for o in opps:
    print(o, dict(tot[o]))
