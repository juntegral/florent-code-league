"""Task 3: arm fire points by warm replay (docs/selection-argument-8.md 13 R1). For each arm game: opponent script from the
server arm replay, record-mode puppet for the opponent seat (full record), local `fcode run` of the arm upload folder vs the
puppet in the server seats with the game's mapSeed (--tle 10), `branch.py fidelity server local`, then DL lines of the arm's
own method read from the local replay (dl_decode.read, our team only).
  python3 -I experiments/2026-11-25-arg8-material/fires.py [--only N ...] [--jobs 4] [--arm hold ring risk]
Writes fires/<gid>.json; local replays stay in the scratch folder (outside the repo). Failed commands print EXIT n."""
import argparse, json, multiprocessing as mp, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common
import branch, dl_decode

METHOD = {"hold": ("line.heal", "harvester_hold"), "ring": ("chain.plan", "ring"), "risk": ("chain.plan", "risk")}
PARAMS = os.path.join(common.ROOT, "bots", "v15", "params.py")
OUT = os.path.join(common.HERE, "fires")

def one(g):
    res = {"gid": g["gid"], "arm": g["arm"], "team": g["team"], "map": g["map"], "seat": g["seat"], "seed": g["seed"]}
    path = os.path.join(OUT, g["gid"] + ".json")
    if g["holdout"]:
        res["refused"] = "holdout " + g["holdout"]; return res
    work = os.path.join(common.WORK, g["gid"]); os.makedirs(work, exist_ok=True)
    sc = branch.build_script(g["path"], g["map"], g["team_id"])
    pup = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp"), mode="record")
    ours = os.path.join(common.UP, common.UPDIR[g["arm"]])
    a, b = (ours, pup) if g["seat"] == "A" else (pup, ours)
    loc = os.path.join(work, "local.replay26")
    cmd = [common.FCODE, "run", a, b, "maps/%s.map26" % g["map"], "--seed", str(g["seed"]), "--tle", "10", "--json", "--replay", loc]
    t = time.time()
    p = subprocess.run(cmd, cwd=common.ROOT, capture_output=True, text=True)
    res["sec"] = round(time.time() - t, 1)
    if p.returncode != 0:
        print("EXIT %d fcode run %s: %s" % (p.returncode, g["gid"], (p.stderr or p.stdout)[-200:]), flush=True)
        res["error"] = "run failed"; return res
    fid = branch.fidelity(g["path"], loc)
    res["fidelity"] = {"first_divergence": fid["first_divergence"], "diff": (fid["diff"] or [])[:3],
                       "server": fid["result_server"], "local": fid["result_local"]}
    d = dl_decode.read(loc, PARAMS, g["seat"])
    dec, meth = METHOD[g["arm"]]
    own = [r for r in d["lines"] if (r["decision"], r["method"]) == (dec, meth)]
    oth = {}
    for r in d["lines"]:
        k = "%s/%s" % (r["decision"], r["method"])
        oth[k] = oth.get(k, 0) + 1
    res["dl_all"] = oth
    res["fires"] = [[r["turn"], r["unit"], r["id"], [r["x"], r["y"]], r["chosen"]] for r in sorted(own, key=lambda r: (r["turn"], r["id"]))]
    res["last_dl_round"] = max([r["turn"] for r in d["lines"]] or [None]) if d["lines"] else None
    fd = fid["first_divergence"]
    res["status"] = "reproduced" if fd is None else ("diverged_after_dl" if res["last_dl_round"] is not None and fd > res["last_dl_round"] else "fire point not found")
    json.dump(res, open(path, "w"), indent=1)
    return res

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*"); ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--arm", nargs="*", default=["hold", "ring", "risk"])
    a = ap.parse_args()
    gs, _ = common.load()
    gs = [g for g in gs if g["arm"] in a.arm]
    if a.only:
        gs = [g for g in gs if any(g["gid"].startswith(o.split(":")[0]) and (":" not in o or g["map"] == o.split(":")[1]) for o in a.only)]
    os.makedirs(OUT, exist_ok=True)
    gs = [g for g in gs if not os.path.isfile(os.path.join(OUT, g["gid"] + ".json")) and os.path.isfile(g["path"])]
    print("$ python3 -I experiments/2026-11-25-arg8-material/fires.py (%d games to run)" % len(gs), flush=True)
    with mp.Pool(a.jobs) as pool:
        for r in pool.imap_unordered(one, gs):
            print("%s %-5s %-12s %-8s seat %s: %s div=%s fires=%s sec=%s" % (r["gid"][:8], r["arm"], r["team"][:12], r["map"], r["seat"],
                  r.get("refused") or r.get("error") or r.get("status"), (r.get("fidelity") or {}).get("first_divergence"),
                  len(r.get("fires") or []), r.get("sec")), flush=True)

if __name__ == "__main__":
    main()
