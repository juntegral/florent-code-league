"""Within-game counterfactual base per arm game (docs/selection-argument-9.md 16 "r_div", 16.2 field list, 16.3 item 1; method of
experiments/2026-11-25-arg9-material/cf9.py): for EVERY arm game (fired or not):
  1. record run: BASE20 (scratch up10/base, the uploaded folder) against the record puppet of the server arm replay, the game's mapSeed, the server seat,
     --tle 10. r_div = rdiv10.first_div(server arm replay, record run) with the arm's ignorable store fields only; the raw (unmasked) first divergence
     is written beside it. r_div None: the base plays the same game (masked): no counterfactual.
  2. react run: puppet mode react, env PUPPET_REACT_FROM = r_div - 1 (the counterfactual base game).
  3. our units' actions in the arm local replay vs the counterfactual at r_div (as cf9.py).
  python3 -I experiments/2026-11-26-arg9b-material/cf10.py [--only gid_prefix ...] [--jobs 4]
Writes cf/<gid>.json; replays in scratch (WORK10/<gid>/cf_rec.replay26, cf_base.replay26). Failed commands print EXIT n."""
import argparse, json, multiprocessing as mp, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common10 as common
import branch, rdiv10

HERE = common.HERE
OUT = os.path.join(HERE, "cf")
BASE = os.path.join(common.UP10, "base")


def run(a, b, g, loc, env=None):
    cmd = [common.FCODE, "run", a, b, "maps/%s.map26" % g["map"], "--seed", str(g["seed"]), "--tle", "10", "--json", "--replay", loc]
    e = dict(os.environ)
    if env:
        e.update(env)
    p = subprocess.run(cmd, cwd=common.ROOT, capture_output=True, text=True, env=e)
    if p.returncode != 0:
        print("EXIT %d %s: %s" % (p.returncode, " ".join(cmd[:4]), (p.stderr or p.stdout)[-200:]), flush=True)
    return p.returncode, cmd


def our_acts(path, seat):
    sc = branch.build_script(path, check_holdout=False)
    born = {str(b[4]): b for b in sc["born"][seat]}
    return sc["teams"][seat], born


def one(g):
    path = os.path.join(OUT, g["gid"] + ".json")
    res = {"gid": g["gid"], "arm": g["arm"], "team": g["team"], "map": g["map"], "seat": g["seat"], "seed": g["seed"]}
    if g["holdout"]:
        res["refused"] = g["holdout"]; return res
    assert g["map"] not in common.SEEN_FORBID
    work = os.path.join(common.WORK10, g["gid"])
    seat = g["seat"]
    t = time.time()
    sc = branch.build_script(g["path"], g["map"], g["team_id"])
    pr = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp"), mode="record")
    loc_rec = os.path.join(work, "cf_rec.replay26")
    a, b = (BASE, pr) if seat == "A" else (pr, BASE)
    rc, cmd = run(a, b, g, loc_rec)
    res["cmd_record"] = " ".join(cmd)
    if rc:
        res["error"] = "record run failed"; json.dump(res, open(path, "w"), indent=1); return res
    ra, _ = branch.state_rows(g["path"])
    rb, _ = branch.state_rows(loc_rec)
    d = rdiv10.first_div(ra, rb, g["arm"])
    res["r_div_raw"] = rdiv10.raw_first_div(ra, rb)
    res["rounds_rec"] = len(rb); res["rounds_arm"] = len(ra)
    if d is None:
        res["r_div"] = None
        res["note"] = "base run identical to the server arm game (field-level masks of the arm)"
        json.dump(res, open(path, "w"), indent=1); return res
    r_div = d["r"]
    res["r_div"] = r_div; res["r_div_kinds"] = d["kinds"]; res["r_div_diff"] = d["diff"]; res["r_div_slots"] = d["slots"]
    pq = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp_react"), mode="react")
    loc_cf = os.path.join(work, "cf_base.replay26")
    a, b = (BASE, pq) if seat == "A" else (pq, BASE)
    rc, cmd = run(a, b, g, loc_cf, {"PUPPET_REACT_FROM": str(r_div - 1)})
    res["cmd_react"] = "PUPPET_REACT_FROM=%d " % (r_div - 1) + " ".join(cmd)
    if rc:
        res["error"] = "react run failed"; json.dump(res, open(path, "w"), indent=1); return res
    fid2 = branch.fidelity(loc_rec, loc_cf)
    res["react_vs_record_first_diff"] = fid2["first_divergence"]
    res["rounds_cf"] = fid2["rounds_local"]
    A, bornA = our_acts(os.path.join(work, "local.replay26"), seat)
    B, bornB = our_acts(loc_cf, seat)
    R = str(r_div)
    ua, ub = A.get(R, {}), B.get(R, {})
    diffs = []
    for uid in sorted(set(ua) | set(ub), key=int):
        if ua.get(uid) != ub.get(uid):
            bn = bornA.get(uid) or bornB.get(uid)
            diffs.append({"unit_id": int(uid), "born": bn[:4] if bn else None, "base_cf": ub.get(uid), "arm": ua.get(uid)})
    res["diffs"] = diffs
    res["sec"] = round(time.time() - t, 1)
    json.dump(res, open(path, "w"), indent=1)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*"); ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    gs, _ = common.load10()
    sel = [g for g in gs if os.path.isfile(os.path.join(HERE, "runs", g["gid"] + ".json"))]
    if a.only:
        sel = [g for g in sel if any(g["gid"].startswith(o) for o in a.only)]
    os.makedirs(OUT, exist_ok=True)
    sel = [g for g in sel if not os.path.isfile(os.path.join(OUT, g["gid"] + ".json"))]
    print("$ python3 -I experiments/2026-11-26-arg9b-material/cf10.py %s(%d games)" % ("--only %s " % " ".join(a.only) if a.only else "", len(sel)), flush=True)
    with mp.Pool(a.jobs) as pool:
        for r in pool.imap_unordered(one, sel):
            print("%s %-6s %-12s %-8s seat %s r_div=%s raw=%s kinds=%s react_vs_rec=%s %s %s" % (r["gid"][:8] + r["gid"][-2:], r["arm"], r["team"][:12], r["map"], r["seat"],
                  r.get("r_div"), r.get("r_div_raw"), r.get("r_div_kinds"), r.get("react_vs_record_first_diff"), r.get("error") or r.get("note") or "", r.get("sec")), flush=True)

if __name__ == "__main__":
    main()
