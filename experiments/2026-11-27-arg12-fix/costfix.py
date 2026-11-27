#!/usr/bin/env python3
"""arg12 fix (section 12, before results): the corrected cost rule (12.2) on the reviewer's mirror. The opponent's first offensive
placer against us is the raider, we are the victim (experiments/2026-11-27-arg12-review/costmirror.py, costraid.py; same sample P,
held-out games and sealed / verdict maps dropped by the count, refuse_holdout called again with both ids before each decode).

The raid = every offensive spike (K non-empty, the count's definition) the first placer put down at b <= 150. Per raid:
  gain  = sum over the raid's killed K buildings (each building once; cause spike, died in [b_i, b_i + 9]) of floor(base x victim
          scale(b_i) / 100)
          + 2.5 x interrupted rounds: for each victim Ti harvester connected at b_i - 1 whose downstream passes a K_i tile, every round
          of [b_i, H_i] in which it is NOT connected in the arm (dead or off the line) and connected in the counterfactual; each
          (harvester, round) once over the raid. Two readings of the counterfactual (the mirror has none):
            U: connected every round (upper bound, as the reviewer's mirror, but dead rounds now count: 12.2 (b))
            P: connected with the harvester's own connected share over [b_i - 20, b_i - 1] (persistence model)
          H_i = min(b_i + 40, last round, first round >= b_i at which a K_i tile whose building died gets a new one of the same kind)
  spent = sum over the raid's spikes of floor(20 x raider scale(b_i) / 100)
          + 10 / raider scale(b_i) x raider build spending in [b_i, min(H_i, spike death)]   (the +10 lasts only while the spike lives,
            R-SCALE-01/05; 12.2 (c))
          + delay x 2.5, delay counted once per raid. The mirror has no counterfactual 'give' for the opponent, so it is bounded:
            D0: delay 0 (the raider would have had no work at home)   D1: delay = the whole walk (b_1 - departure, the old term)
  pass  = gain >= spent.
Counts only, no verdict. Usage:
  FLORENT_SCRATCH=<replay dir of the count> python3 -I experiments/2026-11-27-arg12-fix/costfix.py > experiments/2026-11-27-arg12-fix/costfix_log.txt"""
import json
import os
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-27-arg12-review"))
import costmirror as CM  # noqa: E402

G, SC, cheb = CM.G, CM.SC, CM.cheb


def run(sel):
    G.refuse_holdout(sel["path"], sel["map"], sel["opp_id"])
    G.refuse_holdout(sel["path"], sel["map"], CM.OUR)
    assert sel["map"] not in CM.FORBID
    g = SC.Game(sel["path"])
    S = sel["seat"]
    E = SC.other(S)
    R = g.R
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
            offs.append((b, t, K, pl[0][0] if pl else None, sp))
    if not offs:
        return {"gid": os.path.basename(sel["path"]), "opp": sel["opp_name"], "off": False}
    offs.sort(key=lambda o: o[0])
    pid = offs[0][3]
    mine = [o for o in offs if o[3] == pid] if pid is not None else offs[:1]
    lines = {}

    def line(r):
        if r not in lines:
            lines[r] = g.live_line(S, r)
        return lines[r]
    killed_ids = set()
    gain_b = 0
    cutU = {}
    cutP = {}
    spent = 0.0
    hit1 = False
    for k, (b, t, K, _, sp) in enumerate(mine):
        killed = [l for l in K if l["died"] is not None and b <= l["died"] <= b + 9 and
                  g.cause(l["died"], l["id"], S, l["x"], l["y"]) == "spike"]
        if k == 0:
            hit1 = bool(killed)
        H = min(b + 40, R)
        for l in K:
            if l["died"] is not None and b <= l["died"]:
                for m in lifeS:
                    if m["kind"] == l["kind"] and (m["x"], m["y"]) == (l["x"], l["y"]) and m["born"] >= l["died"]:
                        H = min(H, m["born"])
        scS = scale(lifeS, b)
        for l in killed:
            if l["id"] not in killed_ids:
                killed_ids.add(l["id"])
                gain_b += CM.BASE[l["kind"]] * scS // 100
        fg = G.flow_graph(g.state(b - 1), S)
        reach = G._reach_core(fg)
        kt = set((l["x"], l["y"]) for l in K)
        hv = [p for p, kk in fg["nodes"].items() if kk == "harvester" and p in reach and g.env(p) == G.ORE_TI
              and CM.downstream(fg, p) & kt]
        if k == 0:
            nthrough0 = len(hv)
        for l in lifeS:
            if l["kind"] != "harvester" or (l["x"], l["y"]) not in hv or not g.alive(l, b - 1):
                continue
            p = (l["x"], l["y"])
            pre = [r for r in range(max(1, b - 20), b) if g.alive(l, r)]
            share = (sum(1 for r in pre if p in line(r)) / float(len(pre))) if pre else 1.0
            for r in range(b, H + 1):
                if g.alive(l, r) and p in line(r):
                    continue
                key = (l["id"], r)
                cutU[key] = 1.0
                cutP[key] = max(cutP.get(key, 0.0), share)
        scE = scale(lifeE, b)
        end = H if sp["died"] is None else min(H, sp["died"])
        spend = sum(CM.BASE.get(m["kind"], 0) * scale(lifeE, m["born"] - 1) // 100 for m in lifeE
                    if m["kind"] in CM.BASE and b < m["born"] <= end)
        spent += 20 * scE // 100 + 10.0 / scE * spend
    walk = 0
    if pid is not None and pid in g.bpos:
        pos = g.bpos[pid]
        b0 = mine[0][0]
        home = [r for r in pos if r < b0 and min(cheb(pos[r], q) for q in g.block[E]) <= 5]
        walk = b0 - (max(home) if home else g.byid[pid]["born"])
    gU = gain_b + 2.5 * sum(cutU.values())
    gP = gain_b + 2.5 * sum(cutP.values())
    return {"gid": os.path.basename(sel["path"]), "opp": sel["opp_name"], "map": sel["map"], "off": True, "n": len(mine),
            "hit1": hit1, "gain_bld": gain_b, "cutU": sum(cutU.values()), "cutP": round(sum(cutP.values()), 1), "gainU": gU,
            "gainP": round(gP, 1), "spent": round(spent, 1), "walk": walk,
            "bs": [o[0] for o in mine], "through0": nthrough0}


def main():
    sels = json.load(open(os.path.join(ROOT, "experiments", "2026-11-27-arg12-count", "games.json")))
    with Pool(4) as p:
        rows = p.map(run, sels)
    print("$ python3 -I experiments/2026-11-27-arg12-fix/costfix.py")
    with open(os.path.join(HERE, "costfix_rows.jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    raids = [r for r in rows if r["off"] and r["hit1"]]
    print("games %d, raids (first offensive placer, offensive spikes <= r150) whose first spike is a hit: %d" % (len(rows), len(raids)))

    def med(v):
        v = sorted(v)
        return v[len(v) // 2] if v else None
    for name, sub in [("ALL", raids)] + [(o, [r for r in raids if r["opp"] == o]) for o in sorted(set(r["opp"] for r in raids))]:
        def miss(gk, d):
            return sum(1 for r in sub if r["spent"] + 2.5 * (r["walk"] if d else 0) > r[gk])
        print("%-13s raids %2d | cost miss U/D0 %2d  U/D1 %2d  P/D0 %2d  P/D1 %2d | median gain U %.1f P %.1f (bld %s, cutU %s) spent %s walk %s"
              % (name, len(sub), miss("gainU", 0), miss("gainU", 1), miss("gainP", 0), miss("gainP", 1),
                 med([r["gainU"] for r in sub]), med([r["gainP"] for r in sub]), med([r["gain_bld"] for r in sub]),
                 med([r["cutU"] for r in sub]), med([r["spent"] for r in sub]), med([r["walk"] for r in sub])))
    # break-even delay: the largest delay (rounds) at which each raid still passes, P reading
    be = sorted(max(0.0, (r["gainP"] - r["spent"]) / 2.5) for r in raids)
    print("break-even delay (rounds, P reading): quartiles %s %s %s; raids passing with delay <= 10: %d, <= 20: %d, <= 30: %d of %d" % (
        be[len(be) // 4], be[len(be) // 2], be[3 * len(be) // 4], sum(1 for x in be if x >= 10), sum(1 for x in be if x >= 20),
        sum(1 for x in be if x >= 30), len(be)))


if __name__ == "__main__":
    main()
