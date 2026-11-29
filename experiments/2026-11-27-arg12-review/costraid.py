#!/usr/bin/env python3
"""arg12 review: the same mirror as costmirror.py, scored per RAID instead of per first spike. The raider is the placer of the
opponent's first offensive spike against us (<= r150); its raid is every offensive spike it placed at b <= 150. Gain and spent of each
spike as in costmirror.py (7.3), summed over the raid; the walk term (2.5 x rounds from leaving home to its first spike) is charged once.
A raid "passes" when its summed gain >= its summed spent. Counts only, no verdict. Usage:
  FLORENT_SCRATCH=<replay dir> python3 -I experiments/2026-11-27-arg12-review/costraid.py > experiments/2026-11-27-arg12-review/costraid_log.txt"""
import json
import os
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import costmirror as CM  # noqa: E402

G, SC, cheb = CM.G, CM.SC, CM.cheb


def score(g, S, E, lifeS, lifeE, b, t, K, scale):
    R = g.R
    killed = [l for l in K if l["died"] is not None and b <= l["died"] and
              g.cause(l["died"], l["id"], S, l["x"], l["y"]) == "spike"]
    H = min(b + 40, R)
    for l in killed:
        for m in lifeS:
            if m["kind"] == l["kind"] and (m["x"], m["y"]) == (l["x"], l["y"]) and m["born"] >= l["died"]:
                H = min(H, m["born"])
    scS = scale(lifeS, b)
    gain_b = sum(CM.BASE[l["kind"]] * scS // 100 for l in killed if l["died"] <= H)
    fg = G.flow_graph(g.state(b - 1), S)
    reach = G._reach_core(fg)
    kt = set((l["x"], l["y"]) for l in K)
    hv = [p for p, k in fg["nodes"].items() if k == "harvester" and p in reach and g.env(p) == G.ORE_TI
          and CM.downstream(fg, p) & kt]
    hl = {(l["x"], l["y"]): l for l in lifeS if l["kind"] == "harvester" and (l["x"], l["y"]) in hv and g.alive(l, b - 1)}
    cut = 0
    if hl:
        for r in range(b, H + 1):
            line = g.live_line(S, r)
            cut += sum(1 for p, l in hl.items() if g.alive(l, r) and p not in line)
    scE = scale(lifeE, b)
    spend = sum(CM.BASE.get(l["kind"], 0) * scale(lifeE, l["born"] - 1) // 100 for l in lifeE
                if l["kind"] in CM.BASE and b < l["born"] <= H)
    # I6 H6 terms (excluded by 7.3): what the victim spent answering this spike in [b, H] - its rebuilds of econ buildings within
    # Chebyshev 2 of t, its heals of tiles within Chebyshev 1 of t (1 Ti), its builder attacks on t (2 Ti) - and its builders the
    # spike killed (cause spike, at Chebyshev 1 of t, in [b, H]; builder value floor(30 x scale / 100))
    reb = sum(CM.BASE[l["kind"]] * scale(lifeS, l["born"] - 1) // 100 for l in lifeS
              if l["kind"] in CM.ECON and b <= l["born"] <= H and cheb((l["x"], l["y"]), t) <= 2)
    heal = sum(1 for r in range(b, H + 1) for (tm, x, y, _) in g.heals.get(r, ()) if tm == S and cheb((x, y), t) <= 1)
    att = sum(2 for r in range(b, H + 1) for (tm, x, y, _) in g.attacks.get(r, ()) if tm == S and (x, y) == t)
    bk = 0
    for l in g.bots[S]:
        d = l["died"]
        if d is not None and b <= d <= H:
            q = g.bpos[l["id"]].get(d - 1)
            if q is not None and cheb(q, t) <= 1 and g.cause(d, l["id"], S, q[0], q[1]) == "spike":
                bk += 30 * scale(lifeS, d - 1) // 100
    extra = reb + heal + att + bk
    return gain_b + 2.5 * cut, 20 * scE // 100 + 10.0 / scE * spend, any(l["died"] <= b + 9 for l in killed), extra


def run(sel):
    G.refuse_holdout(sel["path"], sel["map"], sel["opp_id"])
    G.refuse_holdout(sel["path"], sel["map"], CM.OUR)
    assert sel["map"] not in CM.FORBID
    g = SC.Game(sel["path"])
    S = sel["seat"]
    E = SC.other(S)
    lifeS = [l for l in g.life if l["team"] == S]
    lifeE = [l for l in g.life if l["team"] == E]

    def scale(life, r):
        return 100 + sum(CM.SHARE.get(l["kind"], 0) for l in life if l["kind"] != "core" and g.alive(l, r))
    offs = []
    for sp in lifeE:
        if sp["kind"] != "spike" or sp["born"] > 150:
            continue
        b, t = sp["born"], (sp["x"], sp["y"])
        K = [l for l in lifeS if l["kind"] in CM.ECON and g.alive(l, b - 1) and cheb((l["x"], l["y"]), t) == 1]
        if K:
            pl = [x for x in g.build_at.get((b, t[0], t[1]), ()) if x[1] == E]
            offs.append((b, t, K, pl[0][0] if pl else None))
    if not offs:
        return {"opp": sel["opp_name"], "off": False}
    offs.sort(key=lambda o: o[0])
    pid = offs[0][3]
    mine = [o for o in offs if o[3] == pid] if pid is not None else offs[:1]
    gain = spent = xtra = 0.0
    hits = 0
    for (b, t, K, _) in mine:
        ga, sp, h, ex = score(g, S, E, lifeS, lifeE, b, t, K, scale)
        gain += ga
        xtra += ex
        spent += sp
        hits += 1 if h else 0
    walk = 0
    if pid is not None and pid in g.bpos:
        pos = g.bpos[pid]
        b0 = mine[0][0]
        home = [r for r in pos if r < b0 and min(cheb(pos[r], q) for q in g.block[E]) <= 5]
        walk = b0 - (max(home) if home else g.byid[pid]["born"])
    return {"opp": sel["opp_name"], "off": True, "n_spikes": len(mine), "hits": hits, "gain": gain, "spent0": spent,
            "spent1": spent + 2.5 * walk, "walk": walk, "xtra": xtra}


def main():
    sels = json.load(open(os.path.join(CM.ROOT, "experiments", "2026-11-27-arg12-count", "games.json")))
    with Pool(4) as p:
        rows = p.map(run, sels)
    print("$ python3 -I experiments/2026-11-27-arg12-review/costraid.py")
    raids = [r for r in rows if r["off"] and r["hits"] > 0]
    print("raids (first offensive placer, its offensive spikes <= r150, >= 1 hit): %d; spikes per raid median %s" % (
        len(raids), sorted(r["n_spikes"] for r in raids)[len(raids) // 2]))
    for name, sub in [("ALL", raids)] + [(o, [r for r in raids if r["opp"] == o]) for o in sorted(set(r["opp"] for r in raids))]:
        f0 = sum(1 for r in sub if r["spent0"] > r["gain"])
        f1 = sum(1 for r in sub if r["spent1"] > r["gain"])
        f2 = sum(1 for r in sub if r["spent0"] > r["gain"] + r["xtra"])
        f3 = sum(1 for r in sub if r["spent1"] > r["gain"] + r["xtra"])
        print("%-13s raids %2d | spent > gain without walk %2d, with walk once %2d | gain + I6 H6 terms: without walk %2d, with walk %2d"
              % (name, len(sub), f0, f1, f2, f3))


if __name__ == "__main__":
    main()
