"""C1' measurement check (docs/selection-argument-12.md 15.3): the margin ledger on the v28 = PKG3 C1 and C2 pairs of
experiments/2026-11-27-arg12-material (arm react vs the part off, the same react puppet, from FROM). Per round r of a window,
n_us(r), n_op(r) = connected titanium harvesters of ours / of the opponent (graphfeat flow graph, the lever's own count, state
after round r). The ledger's flow term is 2.5 x sum over the window of [(n_us - n_op) in the arm - (n_us - n_op) in the part-off
run], split into its two sides:
  us  = sum (n_us,arm - n_us,cf)      (negative: our economy lost harvester-rounds; the detachment's cost, every reading of who did
                                       which ore drops out)
  op  = sum (n_op,cf - n_op,arm)      (positive: the opponent lost harvester-rounds)
Windows: pre = [r_name (C2: r_part), b1 - 1] (before the part's first spike: the opponent side must be about 0, else the
counterfactual drifts on its own: the noise floor), raid = [r_name, close], close = min(190, both runs' ends) (190 = r150 + 40).
Also the r150 margin (the lever) arm vs part-off. Counts only, no verdict; the v28 verdict stands (docs/verdict-arg12.md).
Usage: FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-c1p-count/ledger.py > experiments/2026-11-27-c1p-count/ledger_log.txt"""
import json, os, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
MAT = os.path.join(ROOT, "experiments", "2026-11-27-arg12-material")
sys.path.insert(0, MAT)
import lib28 as L  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-26-arg11-count"))
import graphfeat as G  # noqa: E402
import spike_count as SC  # noqa: E402
SC.RMAX = 1000
PART = {"C1": "raid spike", "C2": "pass spike"}


def nconn(g, team, r):
    fg = G.flow_graph(g.state(r), team)
    reach = G._reach_core(fg)
    return sum(1 for p, k in fg["nodes"].items() if k == "harvester" and p in reach and g.env(p) == G.ORE_TI)


def one(args):
    gid, part, g, pr = args
    G.refuse_holdout(g["path"], g["map"], g["team_id"])
    G.refuse_holdout(g["path"], g["map"], L.common.OUR_ID)
    w = L.wdir(gid)
    ea = os.path.join(w, pr["arm_react"] + ".err")
    ga, gc = SC.Game(os.path.join(w, pr["arm_react"] + ".replay26")), SC.Game(os.path.join(w, pr["cf_react"] + ".replay26"))
    dla = L.dl(ea)
    if part == "C1":
        nm = [rr for k, rr, who, u, xy, kv, rest in dla if k == "raid name"]
        r0 = nm[0] if nm else None
    else:
        r0 = pr.get("r_part")
    sp = [rr for k, rr, who, u, xy, kv, rest in dla if k == PART[part]]
    if r0 is None:
        return None
    S, E = g["seat"], g["opp_side"]
    close = min(190, ga.R, gc.R)
    b1 = sp[0] if sp else close + 1
    rows = {}
    for r in range(r0, close + 1):
        rows[r] = (nconn(ga, S, r), nconn(ga, E, r), nconn(gc, S, r), nconn(gc, E, r))
    def side(lo, hi):
        us = sum(rows[r][0] - rows[r][2] for r in range(lo, hi + 1) if r in rows)
        op = sum(rows[r][3] - rows[r][1] for r in range(lo, hi + 1) if r in rows)
        return us, op, max(0, min(hi, close) - lo + 1)
    out = {"gid": gid, "team": g["team"], "map": g["map"], "part": part, "r0": r0, "b1": sp[0] if sp else None, "close": close,
           "pre": side(r0, min(b1 - 1, close)), "raid": side(r0, close)}
    if 150 in rows:
        a = rows[150]
        out["m150_arm"], out["m150_cf"] = a[0] - a[1], a[2] - a[3]
        out["r150"] = a
    return out


def main():
    print("$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-c1p-count/ledger.py")
    games = L.games()
    work = []
    for gid, run in sorted(L.runs().items()):
        g = games[gid]
        if g["holdout"]:
            continue
        for part in ("C1", "C2"):
            pr = run["pairs"][part]
            if pr.get("react_from") is not None:
                work.append((gid, part, g, pr))
    with Pool(3) as p:
        res = [x for x in p.map(one, work) if x]
    json.dump(res, open(os.path.join(HERE, "ledger.json"), "w"), indent=1)
    for x in res:
        print(x["part"], x["team"][:10], x["map"], "r0=%s b1=%s close=%s pre(us,op,n)=%s raid(us,op,n)=%s m150 arm/cf=%s/%s" % (
            x["r0"], x["b1"], x["close"], x["pre"], x["raid"], x.get("m150_arm"), x.get("m150_cf")))


if __name__ == "__main__":
    main()
