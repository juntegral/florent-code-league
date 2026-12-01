#!/usr/bin/env python3
"""arg12 count, part M: how our builders died on enemy mines in the games of games.json (refuse_holdout with both team ids before each
decode). For each of our builders killed by an E mine (mine event victim): the round, whether it moved into the tile that round (path
entry), whether it was thrown (its tile the round before is more than one step from the mine tile: a Launcher throw, R-MIN-06,
docs/florent-docs.md:1430 can_launch: the bot must be adjacent to the Launcher, diagonals included) and whether a live E launcher stood at
Chebyshev 1 of it the round before, its Chebyshev distance to E's core block, and
whether the mine tile had been within Chebyshev 1 of that builder in an earlier round (it stood next to it before: a probe chance).
Counts only. Usage: FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg12-count/minedeath.py > .../minedeath_log.txt"""
import json, os, sys
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-26-arg11-count"))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import graphfeat as G  # noqa: E402
import spike_count as SC  # noqa: E402
SC.RMAX = 1000
OUR = json.load(open(os.path.join(ROOT, "ops", "config.json")))["our_team_id"]
c = Counter()
rows = []
for sel in json.load(open(os.path.join(HERE, "games.json"))):
    G.refuse_holdout(sel["path"], sel["map"], sel["opp_id"]); G.refuse_holdout(sel["path"], sel["map"], OUR)
    g = SC.Game(sel["path"])
    S = sel["seat"]; E = SC.other(S)
    launch = set()
    for e in g.ev:
        if e[1] == "fire" and e[2] == E and e[3] == "launcher":
            launch.add(e[0])
    mines = {}
    for e in g.ev:
        if e[1] == "mine":
            mines[e[3]] = (e[0], e[2], (e[4], e[5]))
    for vid, (r, mid, mp) in mines.items():
        v = g.byid.get(vid)
        if not v or v["team"] != S or v["kind"] != "builder_bot":
            continue
        m = g.byid.get(mid)
        moved = any(p[0] == r and (p[1], p[2]) == mp for p in v.get("path", []))
        pos = g.bpos[v["id"]]
        prev = pos.get(r - 1)
        jump = prev is not None and abs(prev[0] - mp[0]) + abs(prev[1] - mp[1]) > 1
        lnear = prev is not None and any(l["team"] == E and l["kind"] == "launcher" and g.alive(l, r - 1) and SC.cheb((l["x"], l["y"]), prev) <= 1
                                         for l in g.life)
        thrown = jump
        fresh = prev is not None and lnear and all(l["born"] >= r - 2 for l in g.life if l["team"] == E and l["kind"] == "launcher"
                                                   and g.alive(l, r - 1) and SC.cheb((l["x"], l["y"]), prev) <= 1)
        c[(sel["opp_name"], sel["version"], "fresh")] += fresh
        before = any(SC.cheb(q, mp) == 1 for rr, q in pos.items() if rr < r)
        dE = min(SC.cheb(mp, q) for q in g.core[E])
        mborn = m["born"] if m else None
        k = (sel["opp_name"], sel["version"])
        c[(k, "n")] += 1; c[(k, "moved")] += moved; c[(k, "thrown")] += thrown; c[(k, "lnear")] += lnear; c[(k, "nextto_before")] += before
        rows.append((sel["opp_name"], sel["version"], sel["map"], r, moved, thrown, before, dE, mborn, v["born"], (sel["match_id"], sel["game"])))
print("$ python3 -I experiments/2026-11-27-arg12-count/minedeath.py")
for k in sorted(set(k for k in [kk[0] for kk in c if len(kk) == 2]) if False else set(kk[0] for kk in c if len(kk) == 2)):
    print("%-12s v%d | mine deaths %d | moved onto the mine tile that round %d | thrown (jump > 1 step) %d | E launcher at Chebyshev 1 the round before %d | stood next to the mine tile earlier %d"
          % (k[0], k[1], c[(k, "n")], c[(k, "moved")], c[(k, "thrown")], c[(k, "lnear")], c[(k, "nextto_before")]))
    print("      of those with a launcher beside: every such launcher born in the last two rounds (built next to our builder) %d" % c[(k[0], k[1], "fresh")])
print("thrown deaths by round (opp: <=150 / <=300 / all), and the mine tile's Chebyshev distance to E's core block (median):")
for o in sorted(set(x[0] for x in rows)):
    xs = [x for x in rows if x[0] == o and x[5]]
    ds = sorted(x[7] for x in xs)
    print("  %-12s %d / %d / %d  d_Ecore median %s  games with >=1 thrown death %d" % (o, sum(1 for x in xs if x[3] <= 150), sum(1 for x in xs if x[3] <= 300),
          len(xs), ds[len(ds) // 2] if ds else None, len(set((x[10]) for x in xs))))
print("rows (opp, version, map, round, moved, thrown, next_to_before, d_Ecore, mine_born, builder_born):")
for x in sorted(rows)[:60]:
    print(" ", x)
