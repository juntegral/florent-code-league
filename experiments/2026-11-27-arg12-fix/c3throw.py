#!/usr/bin/env python3
"""arg12 fix 12.5: each thrown mine death of our builder (minedeath.py's test) by the launcher beside it the round before (r - 1):
  new      every such launcher born >= r - 2 (built beside us: y1)
  known    some such launcher born <= r - 2 and inside this builder's own vision (r2 20) after one of its turns in [born, r - 2]
  unseen   the rest (an old launcher this builder never saw before ending beside it)
  none     no live E launcher at Chebyshev 1 of the builder's tile at r - 1
and whether the builder was born before every launcher beside it (it runs first next round: turn order = spawn order,
docs/florent-docs.md:870, so the turn-start step-off (ㄷ) can come first). Same filters as c3base.py. Usage:
  python3 -I experiments/2026-11-27-arg12-fix/c3throw.py <games.json> > experiments/2026-11-27-arg12-fix/c3throw_log.txt (appends per sample)"""
import json
import os
import sys
from collections import Counter
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c3base as B  # noqa: E402

G, SC, cheb = B.G, B.SC, B.cheb


def run(sel):
    G.refuse_holdout(sel["path"], sel["map"], sel["opp_id"])
    G.refuse_holdout(sel["path"], sel["map"], B.OUR)
    assert sel["map"] not in B.FORBID
    g = SC.Game(sel["path"])
    S = sel["seat"]
    E = SC.other(S)
    lau = [l for l in g.life if l["team"] == E and l["kind"] == "launcher"]
    out = []
    for e in g.ev:
        if e[1] != "mine":
            continue
        r, vid, mp = e[0], e[3], (e[4], e[5])
        v = g.byid.get(vid)
        if not v or v["team"] != S or v["kind"] != "builder_bot":
            continue
        pos = g.bpos[vid]
        prev = pos.get(r - 1)
        if prev is None or abs(prev[0] - mp[0]) + abs(prev[1] - mp[1]) <= 1:
            continue
        side = [l for l in lau if g.alive(l, r - 1) and cheb((l["x"], l["y"]), prev) <= 1]
        if not side:
            out.append((sel["opp_name"] + " v%d" % sel["version"], "none", None, r))
            continue
        older = all(v["born"] < l["born"] for l in side)
        if all(l["born"] >= r - 2 for l in side):
            out.append((sel["opp_name"] + " v%d" % sel["version"], "new", older, r))
            continue
        kn = False
        for l in side:
            if l["born"] > r - 2:
                continue
            for q in range(l["born"], r - 1):
                p = pos.get(q)
                if p is not None and (l["x"] - p[0]) ** 2 + (l["y"] - p[1]) ** 2 <= 20:
                    kn = True
                    break
        out.append((sel["opp_name"] + " v%d" % sel["version"], "known" if kn else "unseen", older, r))
    return out


def main():
    sels = [s for s in json.load(open(sys.argv[1])) if s["map"] != "oresund"]
    tag = sys.argv[2] if len(sys.argv) > 2 else ""
    with Pool(4) as p:
        rows = [x for xs in p.map(run, sels) for x in xs]
    print("$ python3 -I experiments/2026-11-27-arg12-fix/c3throw.py %s %s" % (sys.argv[1], tag))
    for o in sorted(set(x[0] for x in rows)):
        c = Counter((x[1], x[2]) for x in rows if x[0] == o)
        c150 = Counter(x[1] for x in rows if x[0] == o and x[3] <= 150)
        print("%-13s thrown deaths %d | new %d (builder older than them %d) | known %d (older %d) | unseen %d (older %d) | none %d | <=r150: %s"
              % (o, sum(c.values()), c[("new", True)] + c[("new", False)], c[("new", True)], c[("known", True)] + c[("known", False)],
                 c[("known", True)], c[("unseen", True)] + c[("unseen", False)], c[("unseen", True)], c[("none", None)], dict(c150)))


if __name__ == "__main__":
    main()
