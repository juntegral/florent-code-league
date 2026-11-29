#!/usr/bin/env python3
"""arg12 review: thrown mine deaths of our builders (minedeath.py's test: on a mine in round r, tile changed by more than one step
from r-1) split by how the builder came to stand beside the launcher: (a) it was itself thrown / moved > 1 step in round r-1 or r-2
(chain throw: it landed there), (b) it walked there in r-1 (entered), (c) it stood there >= 2 rounds (stayed), (d) no E launcher at
Chebyshev 1 at r-1 (picked up in round r after stepping beside it, or R-LAU-05 is wrong). And the round of the death vs the turn
order: is the builder older than every E launcher beside it (it moves first in round r: a step-off is possible) or not.
Same game list as the count (games.json given as argv[1]); held-out filter again with both ids before each decode. Counts only.
Usage: FLORENT_SCRATCH=<replays> python3 -I experiments/2026-11-27-arg12-review/chain.py GAMES.json"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-26-arg11-count"))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import graphfeat as G  # noqa: E402
import spike_count as SC  # noqa: E402

SC.RMAX = 1000
OUR = json.load(open(os.path.join(ROOT, "ops", "config.json")))["our_team_id"]
FORBID = {"sognefjord", "aland", "andoya", "gotland", "varanger", "lofoten", "samso", "inari"}
c = Counter()
for sel in json.load(open(sys.argv[1])):
    assert sel["map"] not in FORBID
    G.refuse_holdout(sel["path"], sel["map"], sel["opp_id"])
    G.refuse_holdout(sel["path"], sel["map"], OUR)
    g = SC.Game(sel["path"])
    S = sel["seat"]
    E = SC.other(S)
    launE = [l for l in g.life if l["team"] == E and l["kind"] == "launcher"]
    for e in g.ev:
        if e[1] != "mine":
            continue
        v = g.byid.get(e[2]) if False else None
    mines = {}
    for e in g.ev:
        if e[1] == "mine":
            mines[e[3]] = (e[0], (e[4], e[5]))
    for vid, (r, mp) in mines.items():
        v = g.byid.get(vid)
        if not v or v["team"] != S or v["kind"] != "builder_bot":
            continue
        pos = g.bpos[vid]
        p1, p2, p3 = pos.get(r - 1), pos.get(r - 2), pos.get(r - 3)
        if p1 is None or abs(p1[0] - mp[0]) + abs(p1[1] - mp[1]) <= 1:
            continue                                      # not thrown
        o = sel["opp_name"]
        c[(o, "thrown")] += 1
        if r <= 150:
            c[(o, "thrown<=150")] += 1
        adj = [l for l in launE if g.alive(l, r - 1) and SC.cheb((l["x"], l["y"]), p1) <= 1]
        if not adj:
            c[(o, "d_no_launcher_r-1")] += 1
            continue
        jump1 = p2 is not None and SC.cheb(p1, p2) > 1
        jump2 = p2 is not None and p3 is not None and SC.cheb(p2, p3) > 1
        if jump1 or jump2:
            c[(o, "a_landed_by_throw")] += 1
        elif p2 is not None and p2 != p1:
            c[(o, "b_walked_in_r-1")] += 1
        else:
            c[(o, "c_stayed")] += 1
        if all(v["born"] < l["born"] for l in adj):
            c[(o, "builder_older_than_all_adjacent_launchers")] += 1
print("$ python3 -I experiments/2026-11-27-arg12-review/chain.py " + os.path.relpath(sys.argv[1], ROOT))
for o in sorted(set(k[0] for k in c)):
    print("%-12s " % o + " | ".join("%s %d" % (k[1], c[k]) for k in sorted(c) if k[0] == o))
