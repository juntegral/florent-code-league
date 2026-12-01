#!/usr/bin/env python3
"""Do the opponents stand in our spikes' reach? Server games since MINV (all maps or the named map), per opponent:
enemy builder-rounds (r <= N) within Chebyshev 1 of a live spike of ours, how many of those were consecutive rounds
on the same tile (stood), damage hits from our spikes on enemy builders, and enemy builders killed by a spike hit.
python3 -I spikeexp.py REPLAYDIR MINV N MAP|all OPP [OPP...]"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

rep, minv, N, mp = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
opps = sys.argv[5:]
rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
seen = set()
tot = {o: Counter() for o in opps}
for r in rows:
    v = r.get("version") or 0
    if v < minv or "match_id" not in r or r.get("opp") not in opps or (mp != "all" and r.get("map") != mp):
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
    sp = [l for l in d["lifetimes"] if l["team"] == us and l["kind"] == "spike" and l["born"] <= N]
    T["our_spikes"] += len(sp)
    for l in d["lifetimes"]:
        if l["team"] != th or l["kind"] != "builder_bot" or l["born"] > N:
            continue
        path = [(l["born"], l["x"], l["y"])] + [tuple(q) for q in l.get("path", [])]
        end = min(N, l["died"] if l["died"] is not None else N)
        # position per round
        pos = {}
        j = 0
        for t in range(l["born"], end + 1):
            while j + 1 < len(path) and path[j + 1][0] <= t:
                j += 1
            pos[t] = (path[j][1], path[j][2])
        prev_in = None
        for t in sorted(pos):
            x, y = pos[t]
            inr = any(s["born"] < t and (s["died"] is None or s["died"] >= t) and
                      max(abs(s["x"] - x), abs(s["y"] - y)) <= 1 for s in sp)
            if inr:
                T["rounds_in_reach"] += 1
                if prev_in == (x, y):
                    T["stood_in_reach"] += 1
                prev_in = (x, y)
            else:
                prev_in = None
    bots = {l["id"]: l for l in d["lifetimes"] if l["team"] == th and l["kind"] == "builder_bot"}
    for e in d["events"]:
        if e[1] == "damage" and e[2] in bots and e[0] <= N:
            fires = [f for f in d["events"] if f[0] == e[0] and f[1] == "fire" and f[2] == us and f[3] == "spike"
                     and tuple(f[6:8]) == (e[5], e[6])]
            if fires:
                T["spike_hits"] += 1
                if e[8] is not None and e[8] <= 0:
                    T["spike_kills"] += 1
for o in opps:
    print(o, dict(tot[o]))
