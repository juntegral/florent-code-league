"""Rerun the counterfactual base (cf.py react run, same PUPPET_REACT_FROM) with the diagnostic copy ship3d_log (base + debug.log) to read the
base's own plan events (V3LOG) and check that its replay equals cf_base.replay26 (branch.fidelity). Output WORK/<gid>/cflog.err and cflog/<gid>.json.
  python3 -I experiments/2026-11-25-arg8-cf/cflog.py"""
import json, multiprocessing as mp, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg8-material"))
import common, branch
OUT = os.path.join(HERE, "cflog"); os.makedirs(OUT, exist_ok=True)

def one(gid):
    cf = json.load(open(os.path.join(HERE, "cf", gid + ".json")))
    work = os.path.join(common.WORK, gid)
    ours = os.path.join(common.UP, "ship3d_log")
    opp = os.path.join(work, "opp_react")
    a, b = (ours, opp) if cf["seat"] == "A" else (opp, ours)
    loc = os.path.join(work, "cflog.replay26")
    cmd = [common.FCODE, "run", a, b, "maps/%s.map26" % cf["map"], "--seed", str(cf["seed"]), "--tle", "10", "--json", "--replay", loc]
    env = dict(os.environ); env["PUPPET_REACT_FROM"] = str(cf["r_div"] - 1)
    p = subprocess.run(cmd, cwd=common.ROOT, capture_output=True, text=True, env=env)
    if p.returncode:
        print("EXIT %d %s" % (p.returncode, gid), flush=True)
    open(os.path.join(work, "cflog.err"), "w").write(p.stderr)
    fid = branch.fidelity(os.path.join(work, "cf_base.replay26"), loc)
    r = {"gid": gid, "exit": p.returncode, "fidelity_vs_cf_base_first_divergence": fid["first_divergence"], "cmd": "PUPPET_REACT_FROM=%d " % (cf["r_div"] - 1) + " ".join(cmd)}
    json.dump(r, open(os.path.join(OUT, gid + ".json"), "w"), indent=1)
    return r

if __name__ == "__main__":
    ids = sorted(f[:-5] for f in os.listdir(os.path.join(HERE, "cf")) if json.load(open(os.path.join(HERE, "cf", f))).get("r_div") is not None)
    print("$ python3 -I experiments/2026-11-25-arg8-cf/cflog.py (%d games)" % len(ids), flush=True)
    with mp.Pool(4) as pool:
        for r in pool.imap_unordered(one, ids):
            print(r["gid"][:8], r["gid"][-2:], "exit", r["exit"], "fidelity_vs_cf_base_first_divergence", r["fidelity_vs_cf_base_first_divergence"], flush=True)
