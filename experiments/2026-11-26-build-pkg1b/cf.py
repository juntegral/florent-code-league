"""Per-part counterfactuals of the PKG1 build (docs/build-pkg1b-2026-11-26.md, check 4): on a server game, the same game with only
one part off, from that part's first divergence.
  arm A  = pkg1log  (PKG1 = P1 + P5, MARK + LOG)
  pair NOP5: A vs nop5log (P1 only = the first PKG1): the part P5, off
  pair NOP1: A vs nop1log (P5 only): the part P1, off
Method (runon.py's): every arm plays the record puppet of the opponent (the server game's opponent actions); r_div(arm) = its first
round whose state differs from the server game (rdiv10.raw_first_div); for a pair FROM = min of the two r_div - 1 (None when neither
arm leaves the server game: the part never changed the game); both arms then play the react puppet from FROM
(PUPPET_REACT_FROM, as runon.py); r_part = the first round where the two react runs differ in state. Before r_part the two arms are
the same game, so r_part is that part's first divergence. Writes runs/cf_<gid>.json; replays and stderr stay in scratch
WORK/<gid>/cf_*. Held-out games and the eight forbidden maps are refused before anything is decoded (runon.one's checks).
  UPSS=<folders from mkup.py> python3 -I experiments/2026-11-26-build-pkg1b/cf.py [--jobs 2] [--only gid_prefix ...]
Failed commands print EXIT n."""
import argparse, json, multiprocessing as mp, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import runon as ro  # noqa: E402  (common9 chdir ROOT, branch, rdiv10)
from runon import common, branch, rdiv10  # noqa: E402

PAIRS = (("nop5", "nop5log"), ("nop1", "nop1log"))


def rows_of(path):
    return branch.state_rows(path)[0]


def play(g, tag, opp, work, name, env=None):
    loc = os.path.join(work, name + ".replay26")
    if os.path.isfile(loc) and os.path.getsize(loc) > 0 and os.path.isfile(loc[:-len(".replay26")] + ".done"):
        return loc
    p = ro.run(g, tag, opp, loc, env)
    if p.returncode:
        return None
    open(loc[:-len(".replay26")] + ".done", "w").write("1")
    return loc


def one(g):
    res = {"gid": g["gid"], "team": g["team"], "map": g["map"], "seat": g["seat"], "seed": g["seed"]}
    assert g["map"] not in common.FORBID
    if g["holdout"]:
        res["refused"] = "holdout"
        return res
    work = os.path.join(ro.WORK, g["gid"])
    os.makedirs(work, exist_ok=True)
    sc = branch.build_script(g["path"], g["map"], g["team_id"])
    pr = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp"), mode="record")
    pq = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp_react"), mode="react")
    srv_rows = rows_of(g["path"])
    rec, rdiv = {}, {}
    for tag in ("pkg1log", "nop5log", "nop1log"):
        loc = play(g, tag, pr, work, "cf_rec_" + tag)
        if loc is None:
            res["error"] = "record run failed " + tag
            return res
        rdiv[tag] = rdiv10.raw_first_div(srv_rows, rows_of(loc))
        rec[tag] = loc
    res["r_div"] = rdiv
    cache = {}

    def react(tag, frm):
        k = (tag, frm)
        if k not in cache:
            cache[k] = play(g, tag, pq, work, "cf_react_%s_%d" % (tag, frm), {"PUPPET_REACT_FROM": str(frm)})
        return cache[k]

    res["pairs"] = {}
    for name, tb in PAIRS:
        ds = [d for d in (rdiv["pkg1log"], rdiv[tb]) if d is not None]
        pr_ = {"r_div_arm": rdiv["pkg1log"], "r_div_cf": rdiv[tb]}
        if not ds:
            pr_["r_part"] = None
            pr_["note"] = "neither arm leaves the server game"
        else:
            frm = min(ds) - 1
            la, lb = react("pkg1log", frm), react(tb, frm)
            if la is None or lb is None:
                res["error"] = "react run failed " + name
                return res
            pr_["react_from"] = frm
            pr_["r_part"] = rdiv10.raw_first_div(rows_of(la), rows_of(lb))
            f = branch.fidelity(la, lb)
            pr_["result"] = {"arm": f["result_server"], "cf": f["result_local"]}
            pr_["rounds"] = {"arm": f["rounds_server"], "cf": f["rounds_local"]}
            pr_["arm_replay"] = os.path.basename(la)
            pr_["cf_replay"] = os.path.basename(lb)
        res["pairs"][name] = pr_
    os.makedirs(os.path.join(HERE, "runs"), exist_ok=True)
    json.dump(res, open(os.path.join(HERE, "runs", "cf_" + g["gid"] + ".json"), "w"), indent=1)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    gs, _ = common.load9()
    gs = [g for g in gs if g["arm"] == "holdn" and os.path.isfile(g["path"])]
    if a.only:
        gs = [g for g in gs if any(g["gid"].startswith(o) for o in a.only)]
    print("$ UPSS=$S/up python3 -I %s --jobs %d%s (%d games)" % (os.path.relpath(__file__, common.ROOT), a.jobs,
          " --only " + " ".join(a.only) if a.only else "", len(gs)), flush=True)
    with mp.Pool(a.jobs) as pool:
        for r in pool.imap_unordered(one, gs):
            ps = r.get("pairs") or {}
            print("%s %-12s %-8s %s r_div=%s %s" % (r["gid"][:8] + r["gid"][-2:], r["team"][:12], r["map"],
                  r.get("refused") or r.get("error") or "ok", r.get("r_div"),
                  " ".join("%s: r_part=%s from=%s" % (k, v.get("r_part"), v.get("react_from")) for k, v in ps.items())), flush=True)


if __name__ == "__main__":
    main()
