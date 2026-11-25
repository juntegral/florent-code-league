"""Counterfactual base per fired arm game (docs/selection-argument-8.md 14 method, selection-argument-9 13' 1, 3, 5): for each holdn game with a
line.heal/harvester_hold take line and each fold game with a strike/fold fold_start line:
  1. record run: the new base folder (scratch up9/base, as uploaded) vs the opponent record puppet of the server arm replay, game's mapSeed,
     server seats, --tle 10; r_div = branch.fidelity(server arm replay, record run).first_divergence (None: base identical, no counterfactual)
  2. react run: puppet mode react, env PUPPET_REACT_FROM = r_div - 1; this replay is the counterfactual base.
  3. our first differing action at r_div (base cf vs arm local replay).
  python3 -I experiments/2026-11-25-arg9-material/cf9.py [--only gid_prefix ...] [--jobs 4]
Writes cf/<gid>.json; replays in scratch (WORK9/<gid>/cf_rec.replay26, cf_base.replay26). Failed commands print EXIT n."""
import argparse, json, multiprocessing as mp, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common9 as common
import branch

HERE = common.HERE
OUT = os.path.join(HERE, "cf")
BASE = os.path.join(common.UP9, "base")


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


def fires_of(run_json):
    if run_json["arm"] == "holdn":
        return [d for d in run_json["dl"] if d[5] == "line.heal" and d[6] == "harvester_hold" and d[7] == "heal"]
    if run_json["arm"] == "fold":
        return [d for d in run_json["dl"] if d[5] == "strike" and d[6] == "fold" and d[7] == "fold_start"]
    return []


def one(g):
    path = os.path.join(OUT, g["gid"] + ".json")
    f = json.load(open(os.path.join(HERE, "runs", g["gid"] + ".json")))
    fr = fires_of(f)
    res = {"gid": g["gid"], "arm": g["arm"], "team": g["team"], "map": g["map"], "seat": g["seat"], "seed": g["seed"], "r_fire": min(x[0] for x in fr)}
    work = os.path.join(common.WORK9, g["gid"])
    sc = branch.build_script(g["path"], g["map"], g["team_id"])
    if g["holdout"]:
        res["refused"] = g["holdout"]; return res
    seat = g["seat"]
    t = time.time()
    pr = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp"), mode="record")
    loc_rec = os.path.join(work, "cf_rec.replay26")
    a, b = (BASE, pr) if seat == "A" else (pr, BASE)
    rc, cmd = run(a, b, g, loc_rec)
    res["cmd_record"] = " ".join(cmd)
    if rc:
        res["error"] = "record run failed"; return res
    fid = branch.fidelity(g["path"], loc_rec)
    r_div = fid["first_divergence"]
    res["r_div"] = r_div
    res["fid_diff"] = (fid["diff"] or [])[:2]
    if r_div is None:
        res["note"] = "base run identical to server arm game"
        json.dump(res, open(path, "w"), indent=1); return res
    pq = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp_react"), mode="react")
    loc_cf = os.path.join(work, "cf_base.replay26")
    a, b = (BASE, pq) if seat == "A" else (pq, BASE)
    env = {"PUPPET_REACT_FROM": str(r_div - 1)}
    rc, cmd = run(a, b, g, loc_cf, env)
    res["cmd_react"] = "PUPPET_REACT_FROM=%d " % (r_div - 1) + " ".join(cmd)
    if rc:
        res["error"] = "react run failed"; return res
    fid2 = branch.fidelity(loc_rec, loc_cf)
    res["react_vs_record_first_diff"] = fid2["first_divergence"]
    res["rounds_cf"] = fid2["rounds_local"]; res["rounds_rec"] = fid2["rounds_server"]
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
    gs, _ = common.load9()
    sel = []
    for g in gs:
        p = os.path.join(HERE, "runs", g["gid"] + ".json")
        if g["arm"] in ("holdn", "fold") and os.path.isfile(p) and fires_of(json.load(open(p))):
            sel.append(g)
    if a.only:
        sel = [g for g in sel if any(g["gid"].startswith(o) for o in a.only)]
    os.makedirs(OUT, exist_ok=True)
    sel = [g for g in sel if not os.path.isfile(os.path.join(OUT, g["gid"] + ".json"))]
    print("$ python3 -I experiments/2026-11-25-arg9-material/cf9.py %s(%d games)" % ("--only %s " % " ".join(a.only) if a.only else "", len(sel)), flush=True)
    with mp.Pool(a.jobs) as pool:
        for r in pool.imap_unordered(one, sel):
            print("%s %-5s %-12s %-8s seat %s r_fire=%s r_div=%s react_vs_rec=%s %s %s" % (r["gid"][:8] + r["gid"][-2:], r["arm"], r["team"][:12], r["map"], r["seat"],
                  r.get("r_fire"), r.get("r_div"), r.get("react_vs_record_first_diff"), r.get("error") or r.get("note") or "", r.get("sec")), flush=True)

if __name__ == "__main__":
    main()
