"""Task A (docs/selection-argument-8.md 14): within-game counterfactual base. For every arm game with >=1 fire:
  1. record run: base folder ship3d vs the opponent record puppet (from the server arm replay), game's mapSeed, server seats, --tle 10
  2. r_div = branch.fidelity(server arm replay, record run).first_divergence
  3. react run: same, puppet mode react, env PUPPET_REACT_FROM = r_div - 1 (reactions start at round r_div: branch.py PUPPET
     `r > REACT_FROM`); this replay is the counterfactual base.
  4. first differing action of ours at r_div (base cf vs arm), r_fire = first fire round from fires/<gid>.json.
  python3 -I experiments/2026-11-25-arg8-cf/cf.py [--only gid_prefix ...] [--jobs 4]
Writes cf/<gid>.json; replays stay in scratch (WORK/<gid>/cf_rec.replay26, cf_base.replay26). Failed commands print EXIT n."""
import argparse, json, multiprocessing as mp, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg8-material"))
import common
import branch

MAT = os.path.join(common.HERE)
OUT = os.path.join(HERE, "cf")
BASE = os.path.join(common.UP, "ship3d")


def run(a, b, mp_, seed, loc, env=None):
    cmd = [common.FCODE, "run", a, b, "maps/%s.map26" % mp_, "--seed", str(seed), "--tle", "10", "--json", "--replay", loc]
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
    f = json.load(open(os.path.join(MAT, "fires", g["gid"] + ".json")))
    res = {"gid": g["gid"], "arm": g["arm"], "team": g["team"], "map": g["map"], "seat": g["seat"], "seed": g["seed"],
           "fires": f["fires"], "r_fire": min(x[0] for x in f["fires"])}
    work = os.path.join(common.WORK, g["gid"])
    sc = branch.build_script(g["path"], g["map"], g["team_id"])   # holdout check (both ids done in common.load)
    if g["holdout"]:
        res["refused"] = g["holdout"]; return res
    seat = g["seat"]
    t = time.time()
    # 1 record
    pr = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp"), mode="record")
    loc_rec = os.path.join(work, "cf_rec.replay26")
    a, b = (BASE, pr) if seat == "A" else (pr, BASE)
    rc, cmd = run(a, b, g["map"], g["seed"], loc_rec)
    res["cmd_record"] = " ".join(cmd)
    if rc:
        res["error"] = "record run failed"; return res
    fid = branch.fidelity(g["path"], loc_rec)
    r_div = fid["first_divergence"]
    res["r_div"] = r_div
    res["fid_diff"] = (fid["diff"] or [])[:2]
    res["rec_result"] = fid["result_local"]; res["server_result"] = fid["result_server"]
    if r_div is None:
        res["note"] = "base run identical to server arm game"; return res
    # 3 react
    pq = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp_react"), mode="react")
    loc_cf = os.path.join(work, "cf_base.replay26")
    a, b = (BASE, pq) if seat == "A" else (pq, BASE)
    env = {"PUPPET_REACT_FROM": str(r_div - 1)}
    rc, cmd = run(a, b, g["map"], g["seed"], loc_cf, env)
    res["cmd_react"] = "PUPPET_REACT_FROM=%d " % (r_div - 1) + " ".join(cmd)
    if rc:
        res["error"] = "react run failed"; return res
    res["cf_result"] = branch.fidelity(g["path"], loc_cf)["result_local"]
    fid2 = branch.fidelity(loc_rec, loc_cf)
    res["react_vs_record_first_diff"] = fid2["first_divergence"]
    res["rounds_cf"] = fid2["rounds_local"]; res["rounds_rec"] = fid2["rounds_server"]
    # 4 first differing action of ours
    arm_loc = os.path.join(work, "local.replay26")
    A, bornA = our_acts(arm_loc, seat)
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
    gs, _ = common.load()
    gs = [g for g in gs if os.path.isfile(os.path.join(MAT, "fires", g["gid"] + ".json")) and json.load(open(os.path.join(MAT, "fires", g["gid"] + ".json"))).get("fires")]
    if a.only:
        gs = [g for g in gs if any(g["gid"].startswith(o) for o in a.only)]
    os.makedirs(OUT, exist_ok=True)
    gs = [g for g in gs if not os.path.isfile(os.path.join(OUT, g["gid"] + ".json"))]
    print("$ python3 -I experiments/2026-11-25-arg8-cf/cf.py %s(%d games)" % ("--only %s " % " ".join(a.only) if a.only else "", len(gs)), flush=True)
    with mp.Pool(a.jobs) as pool:
        for r in pool.imap_unordered(one, gs):
            print("%s %-5s %-12s %-8s seat %s r_fire=%s r_div=%s react_vs_rec=%s %s %s" % (
                r["gid"][:8] + r["gid"][-2:], r["arm"], r["team"][:12], r["map"], r["seat"], r.get("r_fire"), r.get("r_div"),
                r.get("react_vs_record_first_diff"), r.get("error") or r.get("note") or "", r.get("sec")), flush=True)

if __name__ == "__main__":
    main()
