#!/usr/bin/env python3
"""arg12 review: would the behaviour C1 copies pass argument 12's cost rule (7.3)? Mirror check on the count sample P.

In each game of experiments/2026-11-27-arg12-count/games.json (held-out games and sealed / verdict maps were dropped there; refuse_holdout
is called again here with both team ids before each decode), take the opponent's FIRST offensive spike against us at round <= 150
(E spike with an S harvester / conveyor / splitter alive at Chebyshev 1 at b-1, the count's definition) and score it with 7.3, the
opponent as the raider and us as the victim:
  K       = our harvester / conveyor / splitter alive at b-1 at Chebyshev 1 of the spike tile t
  hit     = some K building dies with cause spike (spike_count.Game.cause) by b+9 (7.2 (i), the arm side only)
  H       = min(b+40, last round, first round >= b at which one of the K tiles that lost its building gets a new building of the same
            kind of ours)  [7.3 does not say which tile; this reads "any K tile"]
  gain    = sum over killed K (by spike, in [b, H]) of floor(base x our scale(b) / 100) (base 20 / 3 / 6)
            + 2.5 x sum over our Ti harvesters connected at b-1 whose downstream path passes a K tile of the rounds in [b, H] they are
              alive but NOT connected. The counterfactual is taken as "connected every alive round": an UPPER bound on the cut flow.
  spent   = floor(20 x E scale(b) / 100)
            + 10 / E scale(b) x E build spending in [b, H] (sum of floor(base x E scale at birth / 100) of E buildings and builders
              born in [b, H])
            + walk x 2.5, walk = b - (last round < b the placer stood within Chebyshev 5 of E's core block; its birth round if never)
              [7.3 charges "name round to b"; the opponent's name round is not in the replay, so departure from home stands in]
  cost miss = spent > gain. Reported with and without the walk term.
Counts only, no verdict. Usage:
  FLORENT_SCRATCH=<replay dir> python3 -I experiments/2026-11-27-arg12-review/costmirror.py > experiments/2026-11-27-arg12-review/costmirror_log.txt"""
import json
import os
import sys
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
SHARE = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10,
         "builder_bot": 20, "gunner": 20, "sentinel": 20}
BASE = {"conveyor": 3, "splitter": 6, "barrier": 3, "mine": 6, "harvester": 20, "launcher": 20, "spike": 20,
        "builder_bot": 30, "gunner": 20, "sentinel": 30}
ECON = ("harvester", "conveyor", "splitter")
cheb = SC.cheb


def downstream(g, p):
    seen, st = {p}, [p]
    while st:
        u = st.pop()
        for q in g["edges"].get(u, ()):
            if q != G.CORE and q not in seen:
                seen.add(q)
                st.append(q)
    return seen


def run(sel):
    G.refuse_holdout(sel["path"], sel["map"], sel["opp_id"])
    G.refuse_holdout(sel["path"], sel["map"], OUR)
    assert sel["map"] not in FORBID
    g = SC.Game(sel["path"])
    S = sel["seat"]
    E = SC.other(S)
    R = g.R
    lifeS = [l for l in g.life if l["team"] == S]
    lifeE = [l for l in g.life if l["team"] == E]

    def scale(life, r):
        return 100 + sum(SHARE.get(l["kind"], 0) for l in life if l["kind"] != "core" and g.alive(l, r))
    offs = []
    for sp in lifeE:
        if sp["kind"] != "spike" or sp["born"] > 150:
            continue
        b, t = sp["born"], (sp["x"], sp["y"])
        K = [l for l in lifeS if l["kind"] in ECON and g.alive(l, b - 1) and cheb((l["x"], l["y"]), t) == 1]
        if K:
            offs.append((b, t, sp, K))
    if not offs:
        return {"gid": os.path.basename(sel["path"]), "opp": sel["opp_name"], "map": sel["map"], "off": False}
    offs.sort(key=lambda o: o[0])
    b, t, sp, K = offs[0]
    killed = [l for l in K if l["died"] is not None and b <= l["died"] and
              g.cause(l["died"], l["id"], S, l["x"], l["y"]) == "spike"]
    hit = any(l["died"] <= b + 9 for l in killed)
    H = min(b + 40, R)
    for l in killed:
        for m in lifeS:
            if m["kind"] == l["kind"] and (m["x"], m["y"]) == (l["x"], l["y"]) and m["born"] >= l["died"]:
                H = min(H, m["born"])
    scS = scale(lifeS, b)
    gain_b = sum(BASE[l["kind"]] * scS // 100 for l in killed if l["died"] <= H)
    st = g.state(b - 1)
    fg = G.flow_graph(st, S)
    reach = G._reach_core(fg)
    ktiles = set((l["x"], l["y"]) for l in K)
    hv = [p for p, k in fg["nodes"].items() if k == "harvester" and p in reach and g.env(p) == G.ORE_TI
          and downstream(fg, p) & ktiles]
    hl = {}
    for l in lifeS:
        if l["kind"] == "harvester" and (l["x"], l["y"]) in hv and g.alive(l, b - 1):
            hl[(l["x"], l["y"])] = l
    cut = 0
    for r in range(b, H + 1):
        line = g.live_line(S, r)
        for p, l in hl.items():
            if g.alive(l, r) and p not in line:
                cut += 1
    gain = gain_b + 2.5 * cut
    H40 = min(b + 40, R)                     # variant: no rebuild cut of the horizon
    gain_b40 = sum(BASE[l["kind"]] * scS // 100 for l in killed if l["died"] <= H40)
    cut40 = 0
    for r in range(b, H40 + 1):
        line = g.live_line(S, r)
        for p, l in hl.items():
            if g.alive(l, r) and p not in line:
                cut40 += 1
    gain40 = gain_b40 + 2.5 * cut40
    scE = scale(lifeE, b)
    spike_c = 20 * scE // 100
    spend = sum(BASE.get(l["kind"], 0) * scale(lifeE, l["born"] - 1) // 100 for l in lifeE
                if l["kind"] in BASE and b < l["born"] <= H)
    mult = 10.0 / scE * spend
    pl = [x for x in g.build_at.get((b, t[0], t[1]), ()) if x[1] == E]
    pid = pl[0][0] if pl else None
    walk = None
    if pid is not None and pid in g.bpos:
        pos = g.bpos[pid]
        home = [r for r in pos if r < b and min(cheb(pos[r], q) for q in g.block[E]) <= 5]
        walk = b - (max(home) if home else g.byid[pid]["born"])
    spent0 = spike_c + mult
    spent1 = spent0 + 2.5 * (walk or 0)
    return {"gid": os.path.basename(sel["path"]), "opp": sel["opp_name"], "map": sel["map"], "off": True, "b": b,
            "hit": hit, "K": len(K), "killed": len(killed), "gain_bld": gain_b, "cut_rounds": cut, "n_harv_through": len(hl),
            "gain": gain, "spike": spike_c, "mult": round(mult, 1), "walk": walk, "spent0": round(spent0, 1),
            "spent1": round(spent1, 1), "H": H, "gain40": gain40, "cut40": cut40}


def main():
    sels = json.load(open(os.path.join(ROOT, "experiments", "2026-11-27-arg12-count", "games.json")))
    with Pool(4) as p:
        rows = p.map(run, sels)
    print("$ python3 -I experiments/2026-11-27-arg12-review/costmirror.py")
    with open(os.path.join(HERE, "costmirror_rows.jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    off = [r for r in rows if r["off"]]
    hits = [r for r in off if r["hit"]]
    print("games %d, with an E offensive spike <= r150 %d, first one a hit (K killed by spike <= b+9) %d" % (len(rows), len(off), len(hits)))

    def med(v):
        v = sorted(v)
        return v[len(v) // 2] if v else None
    for name, sub in [("ALL", hits)] + [(o, [r for r in hits if r["opp"] == o]) for o in sorted(set(r["opp"] for r in hits))]:
        if not sub:
            continue
        m0 = sum(1 for r in sub if r["spent0"] > r["gain"])
        m1 = sum(1 for r in sub if r["spent1"] > r["gain"])
        print("%-13s hits %2d | cost miss without walk %2d (%.0f%%) | with walk %2d (%.0f%%) | median gain %.1f (bld %.1f, cut rounds %s),"
              " spike %s, mult %s, walk %s" % (name, len(sub), m0, 100.0 * m0 / len(sub), m1, 100.0 * m1 / len(sub),
                                               med([r["gain"] for r in sub]), med([r["gain_bld"] for r in sub]),
                                               med([r["cut_rounds"] for r in sub]), med([r["spike"] for r in sub]),
                                               med([r["mult"] for r in sub]), med([r["walk"] for r in sub if r["walk"] is not None])))
    for name, sub in [("ALL", hits)] + [(o, [r for r in hits if r["opp"] == o]) for o in sorted(set(r["opp"] for r in hits))]:
        m0 = sum(1 for r in sub if r["spent0"] > r["gain40"])
        m1 = sum(1 for r in sub if r["spent1"] > r["gain40"])
        print("variant H = min(b+40, end) (no rebuild cut): %-13s cost miss without walk %2d/%d, with walk %2d/%d; median H-b %s, median cut40 %s"
              % (name, m0, len(sub), m1, len(sub), med([r["H"] - r["b"] for r in sub]), med([r["cut40"] for r in sub])))
    nf = sum(1 for r in hits if r["n_harv_through"] == 0)
    print("hits whose K carried no connected Ti harvester's flow at b-1: %d/%d" % (nf, len(hits)))


if __name__ == "__main__":
    main()
