"""Server-game reruns of the presend10 build: the argument-9 server games of one window (record puppet of the opponent, the server's
seat and mapSeed, --tle 10; as experiments/2026-11-25-build-b1e3fix/runb.py) with the folders rebuilt from HEAD, plain (upload shape) and
REPORT (debug.report: botcore prints V3ERR for a caught exception and the V3 stats lines). Never held-out games or the eight forbidden maps.
  python3 -I experiments/2026-11-25-presend10/runb10.py ARM [--jobs 3]     ARM in base | relay (v20 holdn games), ring, fold
Each game runs the plain folder and the <folder>_report folder; writes runs_<ARM>/<gid>.json: fidelity vs the server replay of both,
V3ERR lines, the V3 stats' errors, max exec us of ours (plain). Failed commands print EXIT n."""
import argparse, json, multiprocessing as mp, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg9-material"))
import common9 as common
import branch, decode

UP10 = os.environ.get("UP10") or os.path.join(common.SCRATCH, "up10")
WORK = os.path.join(common.SCRATCH, "presend10")
GAMES = {"base": "holdn", "relay": "holdn", "ring": "ring", "fold": "fold"}
ARM = None


def one(g):
    res = {"gid": g["gid"], "team": g["team"], "map": g["map"], "seat": g["seat"], "seed": g["seed"]}
    assert g["map"] not in common.FORBID
    if g["holdout"]:
        res["refused"] = "holdout"; return res
    work = os.path.join(WORK, ARM, g["gid"]); os.makedirs(work, exist_ok=True)
    sc = branch.build_script(g["path"], g["map"], g["team_id"])
    pup = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp"), mode="record")
    for tag, folder in (("plain", ARM), ("report", ARM + "_report")):
        ours = os.path.join(UP10, folder)
        a, b = (ours, pup) if g["seat"] == "A" else (pup, ours)
        loc = os.path.join(work, tag + ".replay26")
        cmd = [common.FCODE, "run", a, b, "maps/%s.map26" % g["map"], "--seed", str(g["seed"]), "--tle", "10", "--json", "--replay", loc]
        p = subprocess.run(cmd, cwd=common.ROOT, capture_output=True, text=True)
        if p.returncode != 0:
            print("EXIT %d fcode run %s %s: %s" % (p.returncode, g["gid"], tag, (p.stderr or p.stdout)[-200:]), flush=True)
            res["error"] = "run failed"; return res
        open(os.path.join(work, tag + ".err"), "w").write(p.stderr)
        fid = branch.fidelity(g["path"], loc)
        res[tag + "_first_divergence"] = fid["first_divergence"]
        res[tag + "_result"] = [fid["result_server"], fid["result_local"], fid["rounds_server"], fid["rounds_local"]]
        D = decode.decode(loc, False)
        res[tag + "_max_us"] = D["result"]["max_exec_us"][g["seat"]]
        if tag == "report":
            res["v3err"] = [l.strip() for l in p.stderr.splitlines() if l.startswith("V3ERR")]
            errs = 0
            for l in p.stderr.splitlines():
                if l.startswith("V3 {"):
                    try:
                        errs = max(errs, 0) + 0
                        j = json.loads(l[3:]); errs += j.get("errors", 0) if j["team"] == g["seat"] else 0
                    except Exception:
                        pass
            res["v3_errors_ours"] = errs
    json.dump(res, open(os.path.join(HERE, "runs_" + ARM, g["gid"] + ".json"), "w"), indent=1)
    return res


def main():
    global ARM
    ap = argparse.ArgumentParser(); ap.add_argument("arm"); ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args(); ARM = a.arm
    gs, _ = common.load9()
    gs = [g for g in gs if g["arm"] == GAMES[ARM] and os.path.isfile(g["path"])]
    os.makedirs(os.path.join(HERE, "runs_" + ARM), exist_ok=True)
    print("$ python3 -I %s %s --jobs %d (%d games)" % (os.path.relpath(__file__, common.ROOT), ARM, a.jobs, len(gs)), flush=True)
    with mp.Pool(a.jobs) as pool:
        for r in pool.imap_unordered(one, gs):
            print("%s %-12s %-8s seat %s: %s plain_div=%s report_div=%s v3err=%s errs=%s us=%s/%s" % (r["gid"][:8] + r["gid"][-2:], r["team"][:12], r["map"], r["seat"],
                  r.get("refused") or r.get("error") or "ok", r.get("plain_first_divergence"), r.get("report_first_divergence"), len(r.get("v3err", [])),
                  r.get("v3_errors_ours"), r.get("plain_max_us"), r.get("report_max_us")), flush=True)

if __name__ == "__main__":
    main()
