#!/usr/bin/env python3
"""arg12 count, part M2: does our builders' mine check (bots/v15/builder.py step_safe -> mines.probe: can_fire on an adjacent empty tile,
R-MIN-01) work in the server games of games.json? Counts, per opponent and version: our builder attacks whose target tile held a live E
mine (mines.clear attacks a found mine), E mines removed by our builder attacks (damage events on the mine), our builders killed by E
mines, and E mines that were ever orthogonally next to one of our builders (probe chances). refuse_holdout with both team ids first.
Usage: FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg12-count/minedetect.py > .../minedetect_log.txt"""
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
for sel in json.load(open(os.path.join(HERE, "games.json"))):
    G.refuse_holdout(sel["path"], sel["map"], sel["opp_id"]); G.refuse_holdout(sel["path"], sel["map"], OUR)
    g = SC.Game(sel["path"])
    S = sel["seat"]; E = SC.other(S)
    k = (sel["opp_name"], sel["version"])
    minesE = [l for l in g.life if l["team"] == E and l["kind"] == "mine"]
    mt = {}
    for l in minesE:
        mt.setdefault((l["x"], l["y"]), []).append(l)
    c[(k, "games")] += 1
    c[(k, "emines")] += len(minesE)
    for r, lst in g.attacks.items():
        for (at, tx, ty, aid) in lst:
            if at != S:
                continue
            c[(k, "our_attacks")] += 1
            if any(g.alive(l, r) for l in mt.get((tx, ty), ())):
                c[(k, "attack_on_mine")] += 1
    for l in minesE:
        if l["died"] is not None and (l["died"], l["id"]) in g.dmg or (l["died"] is not None and l["id"] not in g.mine_v.values()
                                                                        and any(at == S and (tx, ty) == (l["x"], l["y"])
                                                                                for rr in (l["died"], l["died"] - 1)
                                                                                for (at, tx, ty, _) in g.attacks.get(rr, []))):
            c[(k, "mine_removed_by_us")] += 1
        nxt = False
        for b in g.bots[S]:
            for rr, q in g.bpos[b["id"]].items():
                if g.alive(l, rr) and abs(q[0] - l["x"]) + abs(q[1] - l["y"]) == 1:
                    nxt = True
                    break
            if nxt:
                break
        c[(k, "mine_next_to_our_bot")] += nxt
    for vid, r in g.mine_v.items():
        v = g.byid.get(vid)
        if v and v["team"] == S and v["kind"] == "builder_bot":
            c[(k, "our_mine_deaths")] += 1
print("$ python3 -I experiments/2026-11-27-arg12-count/minedetect.py")
print("opp version | games | E mines | E mines ever orthogonally next to our builder | our builder attacks | ... on a live E mine | "
      "E mines removed by our attacks | our builders killed by E mines")
for k in sorted(set(k for k, _ in c)):
    print("%-12s v%d | %d | %d | %d | %d | %d | %d | %d" % (k[0], k[1], c[(k, "games")], c[(k, "emines")], c[(k, "mine_next_to_our_bot")],
                                                        c[(k, "our_attacks")], c[(k, "attack_on_mine")], c[(k, "mine_removed_by_us")],
                                                        c[(k, "our_mine_deaths")]))
