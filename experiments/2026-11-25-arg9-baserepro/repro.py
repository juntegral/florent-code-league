"""Argument 9 section 13' item 1: the new base folder (bots/v15 main_ship3d_mark.py as uploaded, scratch up9/base) re-played against
the record puppets of argument 8's 70 v15 server games (base1 + base5), same seat, same mapSeed, --tle 10, then branch.py fidelity.
Reuses experiments/2026-11-25-arg8-material/common.py (game list, holdout check on both team ids). Held-out maps are refused.
  python3 -I experiments/2026-11-25-arg9-baserepro/repro.py [--jobs 4]
Writes out/<gid>.json and summary.txt; local replays stay in scratch. Failed commands print EXIT n."""
import argparse, json, multiprocessing as mp, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg8-material"))
import common
import branch
BASE = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/up9/base"
OUT = os.path.join(HERE, "out")

def one(g):
    res = {"gid": g["gid"], "arm": g["arm"], "team": g["team"], "map": g["map"], "seat": g["seat"], "seed": g["seed"]}
    if g["holdout"]:
        res["refused"] = "holdout " + g["holdout"]; return res
    work = os.path.join(common.WORK.replace("arg8work", "arg9base"), g["gid"]); os.makedirs(work, exist_ok=True)
    sc = branch.build_script(g["path"], g["map"], g["team_id"])
    pup = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp"), mode="record")
    a, b = (BASE, pup) if g["seat"] == "A" else (pup, BASE)
    loc = os.path.join(work, "local.replay26")
    cmd = [common.FCODE, "run", a, b, "maps/%s.map26" % g["map"], "--seed", str(g["seed"]), "--tle", "10", "--json", "--replay", loc]
    t = time.time()
    p = subprocess.run(cmd, cwd=common.ROOT, capture_output=True, text=True)
    res["sec"] = round(time.time() - t, 1)
    if p.returncode != 0:
        print("EXIT %d fcode run %s: %s" % (p.returncode, g["gid"], (p.stderr or p.stdout)[-200:]), flush=True)
        res["error"] = "run failed"; return res
    fid = branch.fidelity(g["path"], loc)
    res["first_divergence"] = fid["first_divergence"]
    res["diff"] = (fid["diff"] or [])[:3]
    res["server"] = fid["result_server"]; res["local"] = fid["result_local"]
    json.dump(res, open(os.path.join(OUT, g["gid"] + ".json"), "w"), indent=1)
    return res

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--jobs", type=int, default=4); a = ap.parse_args()
    gs, _ = common.load()
    gs = [g for g in gs if g["arm"] in ("base1", "base5")]
    os.makedirs(OUT, exist_ok=True)
    print("$ python3 -I experiments/2026-11-25-arg9-baserepro/repro.py --jobs %d (%d v15 games, replays present %d)" % (a.jobs, len(gs), sum(os.path.isfile(g["path"]) for g in gs)), flush=True)
    gs = [g for g in gs if os.path.isfile(g["path"])]
    rs = []
    with mp.Pool(a.jobs) as pool:
        for r in pool.imap_unordered(one, gs):
            rs.append(r)
            print("%s %-5s %-12s %-8s seat %s: %s div=%s diff=%s sec=%s" % (r["gid"][:8], r["arm"], r["team"][:12], r["map"], r["seat"], r.get("refused") or r.get("error") or "ok", r.get("first_divergence"), r.get("diff") if r.get("first_divergence") is not None else "", r.get("sec")), flush=True)
    ok = [r for r in rs if "first_divergence" in r]
    nul = [r for r in ok if r["first_divergence"] is None]
    print("null %d / %d compared (of %d games); refused %d; errors %d" % (len(nul), len(ok), len(rs), sum("refused" in r for r in rs), sum("error" in r for r in rs)))
    for r in sorted(ok, key=lambda r: r["gid"]):
        if r["first_divergence"] is not None:
            print("NONNULL", r["gid"], r["arm"], r["team"], r["map"], r["seat"], "round", r["first_divergence"], r["diff"])

if __name__ == "__main__":
    main()
