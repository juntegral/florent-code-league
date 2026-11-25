"""Rerun each fired arm game (arm folder + debug.log, `<arm>_log` diagnostic copy: only main.py gets {"debug.log": True}; the risk copy also
prints `lim` in the detour event) against the same record puppet and seats; keep stderr (V3LOG event lines) and check that the
replay equals the server arm game (branch.fidelity). Output: WORK/<gid>/armlog.err, armlog.replay26, armlog/<gid>.json.
  python3 -I experiments/2026-11-25-arg8-cf/armlog.py [--jobs 4]"""
import json, multiprocessing as mp, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg8-material"))
import common, branch
MAT = common.HERE
OUT = os.path.join(HERE, "armlog"); os.makedirs(OUT, exist_ok=True)

def one(g):
    work = os.path.join(common.WORK, g["gid"])
    ours = os.path.join(common.UP, common.UPDIR[g["arm"]] + "_log")
    opp = os.path.join(work, "opp")
    a, b = (ours, opp) if g["seat"] == "A" else (opp, ours)
    loc = os.path.join(work, "armlog.replay26")
    cmd = [common.FCODE, "run", a, b, "maps/%s.map26" % g["map"], "--seed", str(g["seed"]), "--tle", "10", "--json", "--replay", loc]
    p = subprocess.run(cmd, cwd=common.ROOT, capture_output=True, text=True)
    if p.returncode:
        print("EXIT %d %s" % (p.returncode, g["gid"]), flush=True)
    open(os.path.join(work, "armlog.err"), "w").write(p.stderr)
    fid = branch.fidelity(g["path"], loc)
    r = {"gid": g["gid"], "arm": g["arm"], "exit": p.returncode, "fidelity_first_divergence": fid["first_divergence"],
         "err_bytes": len(p.stderr), "cmd": " ".join(cmd)}
    json.dump(r, open(os.path.join(OUT, g["gid"] + ".json"), "w"), indent=1)
    return r

if __name__ == "__main__":
    gs, _ = common.load()
    allg = "--all" in sys.argv     # also the arm games without a fire (missed-fire scan, task C)
    gs = [g for g in gs if g["arm"] in ("hold", "ring", "risk") and os.path.isfile(os.path.join(MAT, "fires", g["gid"] + ".json"))
          and (allg or json.load(open(os.path.join(MAT, "fires", g["gid"] + ".json"))).get("fires"))
          and not os.path.isfile(os.path.join(OUT, g["gid"] + ".json")) and not g["holdout"]]
    print("$ python3 -I experiments/2026-11-25-arg8-cf/armlog.py %s(%d games)" % ("--all " if allg else "", len(gs)), flush=True)
    with mp.Pool(4) as pool:
        for r in pool.imap_unordered(one, gs):
            print(r["gid"][:8], r["gid"][-2:], r["arm"], "exit", r["exit"], "fidelity_first_divergence", r["fidelity_first_divergence"], "err", r["err_bytes"], flush=True)
