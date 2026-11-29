#!/usr/bin/env python3
"""arg12 fix 12.5 (item 4): the base of C3 (ㄴ), counted on the v20 holdn window (same PINs, same config base26 = v20) and, for
comparison, on the v27 window. Server records, our side only (refuse_holdout with both ids before each decode; sealed / verdict maps
refused by name).
  known launcher (at our builder u's turn r): an enemy launcher alive at r, born <= r - 2, inside u's own vision (r2 20,
      docs/florent-docs.md:958) from u's position after some turn q in [born, r - 1]. (The bot learns a launcher only from its own
      sensing: mapmem.py:258-264; builder.report_turrets reports no launcher, builder.py:1331-1339.)
  A  = builder-rounds in which u ended its turn at Chebyshev 1 of a known launcher (the exposure-free fact of 12.5)
  A1 = those followed by a throw of u in the next round (u's tile at r+1 more than one step from its tile at r, or u dead at r+1)
  X  = builder-rounds ending within Chebyshev 3 of a known launcher (the exposure)
  T  = thrown mine deaths (minedeath.py's test: mine victim, jump > 1 step from the round before)
Counts only, no verdict. Usage:
  python3 -I experiments/2026-11-27-arg12-fix/c3base.py experiments/2026-11-27-arg12-review/games_windows.json > experiments/2026-11-27-arg12-fix/c3base_log.txt"""
import json
import os
import sys
from collections import defaultdict
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-26-arg11-count"))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import graphfeat as G  # noqa: E402
import spike_count as SC  # noqa: E402

SC.RMAX = 1000
OUR = json.load(open(os.path.join(ROOT, "ops", "config.json")))["our_team_id"]
FORBID = {"sognefjord", "aland", "andoya", "gotland", "varanger", "lofoten", "samso", "inari"}
cheb = SC.cheb


def run(sel):
    G.refuse_holdout(sel["path"], sel["map"], sel["opp_id"])
    G.refuse_holdout(sel["path"], sel["map"], OUR)
    assert sel["map"] not in FORBID
    g = SC.Game(sel["path"])
    S = sel["seat"]
    E = SC.other(S)
    R = g.R
    lau = [l for l in g.life if l["team"] == E and l["kind"] == "launcher"]
    A = A1 = X = T = A150 = X150 = 0
    for u in g.bots[S]:
        pos = g.bpos.get(u["id"], {})
        seen = {}
        for r in sorted(pos):
            if r > R:
                break
            p = pos[r]
            for l in lau:
                if not g.alive(l, r):
                    continue
                q = (l["x"], l["y"])
                kn = l["id"] in seen and seen[l["id"]] <= r - 1 and l["born"] <= r - 2
                if kn:
                    d = cheb(p, q)
                    if d <= 3:
                        X += 1
                        X150 += r <= 150
                    if d == 1:
                        A += 1
                        A150 += r <= 150
                        nx = pos.get(r + 1)
                        if (nx is not None and abs(nx[0] - p[0]) + abs(nx[1] - p[1]) > 1) or u["died"] == r + 1:
                            A1 += 1         # thrown in the next round (or dead in it: a throw onto a mine leaves no position)
            for l in lau:
                if g.alive(l, r) and (l["x"] - p[0]) ** 2 + (l["y"] - p[1]) ** 2 <= 20 and l["id"] not in seen:
                    seen[l["id"]] = r
    for e in g.ev:
        if e[1] != "mine":
            continue
        r, vid, mp = e[0], e[3], (e[4], e[5])
        v = g.byid.get(vid)
        if not v or v["team"] != S or v["kind"] != "builder_bot":
            continue
        prev = g.bpos[vid].get(r - 1)
        if prev is not None and abs(prev[0] - mp[0]) + abs(prev[1] - mp[1]) > 1:
            T += 1
    return {"opp": sel["opp_name"], "v": sel["version"], "map": sel["map"], "A": A, "A1": A1, "X": X, "T": T, "A150": A150,
            "X150": X150, "n_lau": len(lau)}


def main():
    sels = [s for s in json.load(open(sys.argv[1])) if s["map"] != "oresund"]
    with Pool(4) as p:
        rows = p.map(run, sels)
    print("$ python3 -I experiments/2026-11-27-arg12-fix/c3base.py %s" % sys.argv[1])
    agg = defaultdict(lambda: defaultdict(int))
    for r in rows:
        k = (r["v"], r["opp"])
        agg[k]["games"] += 1
        for f in ("A", "A1", "X", "T", "A150", "X150"):
            agg[k][f] += r[f]
        agg[k]["games_A"] += r["A"] > 0
        agg[k]["games_lau"] += r["n_lau"] > 0
    for k in sorted(agg):
        a = agg[k]
        print("v%d %-13s games %d (with an E launcher %d) | A known-adjacent rounds %d (games %d; <=r150 %d), next round thrown %d |"
              " X exposure rounds %d (<=r150 %d) | T thrown mine deaths %d | T per 100 X %.2f"
              % (k[0], k[1], a["games"], a["games_lau"], a["A"], a["games_A"], a["A150"], a["A1"], a["X"], a["X150"], a["T"],
                 100.0 * a["T"] / a["X"] if a["X"] else 0.0))


if __name__ == "__main__":
    main()
