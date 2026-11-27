"""C1' measurement (docs/selection-argument-12.md 15.3): the v28 F2 failures resolved by the arm's own events. For every C1 / C2
scene of experiments/2026-11-27-arg12-material/cf28.json, fid.scene_check (experiments/2026-11-27-build-pkg3/fid.py, the tool of
the v28 counts, 12.3 + 14.2 exemptions) is run again to get ALL counted lines (cf28.json keeps 6), and each counted line is
classed by what the recorded action aimed at IN THE ARM (replay truth of the arm react run, the same round):
  E3 heal   a `heal` on a tile that a spike of the part (placed by then) fired at in the arm in [b, r]
            (the opponent repairs the part's damage; in the part-off run there is no damage, the heal cannot happen)
  E3 shot   a spike / turret line with `no legal target` whose shooter (same tile) fired in the arm that round at a tile of one
            of the part's spikes placed by r, or at the part's builder's tile (the opponent hits the part's own objects)
  drift     anything else (REPATH, RETRY, other fails, shots and heals not aimed at the part's objects): the part-off run left
            the record for its own reasons
A scene stays out of fidelity only if a drift line remains (or F1 fails). Counts only; the v28 verdict stands.
Usage: FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-c1p-count/fidfix.py > experiments/2026-11-27-c1p-count/fidfix_log.txt"""
import collections, json, os, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
MAT = os.path.join(ROOT, "experiments", "2026-11-27-arg12-material")
sys.path.insert(0, MAT)
import lib28 as L  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-26-arg11-count"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-27-build-pkg3"))
import graphfeat as G  # noqa: E402
import spike_count as SC  # noqa: E402
import fid  # noqa: E402
SC.RMAX = 1000


def one(args):
    gid, part, g, pr = args
    G.refuse_holdout(g["path"], g["map"], g["team_id"])
    G.refuse_holdout(g["path"], g["map"], L.common.OUR_ID)
    w = L.wdir(gid)
    la, lb = os.path.join(w, pr["arm_react"] + ".replay26"), os.path.join(w, pr["cf_react"] + ".replay26")
    ea = la[:-9] + ".err"
    sc = fid.scene_check(la, ea, lb, os.path.join(w, "opp_react", "script.json"), g["opp_side"], part, server=g["path"])
    if not sc.get("scene"):
        return None
    b, t = sc["scene"][0], tuple(sc["scene"][1])
    sp = fid.part_spikes(ea, part)
    pu = sp[0][2]
    ga = SC.Game(la)
    S = g["seat"]
    ktiles = set(tuple(v[1]) for v in sc["K"].values())
    part_tiles = lambda r: set(xy for (rr, xy, u) in sp if rr <= r)
    out = {"gid": gid, "team": g["team"], "map": g["map"], "part": part, "b": b, "f1": sc["f1"]["ok"], "lines": collections.Counter(), "drift": []}
    for row in sc["f2"]["counted"]:
        r, text, pos, tile = row["r"], row["text"], tuple(row["pos"]), row["tile"]
        cls = "drift"
        if text.startswith("['heal'") and tile is not None:
            shot = any(ft == S and fk == "spike" and (fx, fy) in part_tiles(rr) and (tx, ty) == tuple(tile)
                       for rr in range(b, r + 1) for (ft, fk, fx, fy, tx, ty) in ga.fires.get(rr, []))
            if shot:
                cls = "E3 heal"
        elif "no legal target" in text:
            tg = [(tx, ty) for (ft, fk, fx, fy, tx, ty) in ga.fires.get(r, []) if ft != S and (fx, fy) == pos]
            pb = ga.bpos.get(pu, {}).get(r) or ga.bpos.get(pu, {}).get(r - 1)
            if tg and all(x in part_tiles(r) or (pb is not None and x == pb) for x in tg):
                cls = "E3 shot"
        out["lines"][cls] += 1
        if cls == "drift":
            out["drift"].append(row)
    out["ok_old"] = sc["f1"]["ok"] and sc["f2"]["ok"]
    out["ok_new"] = sc["f1"]["ok"] and out["lines"]["drift"] == 0
    out["lines"] = dict(out["lines"])
    out["drift"] = out["drift"][:4]
    return out


def main():
    print("$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-c1p-count/fidfix.py")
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
    json.dump(res, open(os.path.join(HERE, "fidfix.json"), "w"), indent=1, default=list)
    for part in ("C1", "C2"):
        s = [x for x in res if x["part"] == part]
        tot = collections.Counter()
        for x in s:
            tot.update(x["lines"])
        print("%s scenes %d | out (old rule) %d share %.3f | out (E3) %d share %.3f | counted lines by class %s" % (
            part, len(s), sum(1 for x in s if not x["ok_old"]), sum(1 for x in s if not x["ok_old"]) / len(s),
            sum(1 for x in s if not x["ok_new"]), sum(1 for x in s if not x["ok_new"]) / len(s), dict(tot)))
        for x in s:
            if not x["ok_new"]:
                print("   still out:", x["team"][:10], x["map"], "b=%d f1=%s" % (x["b"], x["f1"]), x["lines"], [(d["kind"], d["r"], d["text"][:50]) for d in x["drift"]])


if __name__ == "__main__":
    main()
