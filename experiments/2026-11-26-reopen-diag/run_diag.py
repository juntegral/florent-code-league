"""Server-game reruns of the v20 holdn window with the plain base26 folder and the instrumented copy (scratch, DIAG stderr lines),
the method of experiments/2026-11-26-build-r1clean/runss.py: the record puppet of the opponent, the server's seat and mapSeed,
--tle 10. Per game: first divergence of each build against the server replay, and of instr against plain. Held-out games and the
eight forbidden maps are refused before anything is decoded (common9.load9 asserts the map; Holdout.why on both team ids).
  UP=<up folder with base26/ and instr/> python3 -I experiments/2026-11-26-reopen-diag/run_diag.py [--jobs 2] [--tags plain,instr]
Writes runs/<gid>.json; the stderr (DIAG lines) and the replays stay in scratch. Failed commands print EXIT n."""
import argparse, json, multiprocessing as mp, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg9-material"))
import common9 as common  # noqa: E402  (chdir ROOT)
import branch  # noqa: E402

UP = os.environ.get("UP")
WORK = os.path.join(UP, "..", "srv")
FOLD = {"plain": "base26", "instr": "instr"}
TAGS = ("plain", "instr")


def one(g):
    res = {"gid": g["gid"], "team": g["team"], "map": g["map"], "seat": g["seat"], "seed": g["seed"]}
    assert g["map"] not in common.FORBID
    if g["holdout"]:
        res["refused"] = "holdout"
        return res
    work = os.path.join(WORK, g["gid"])
    os.makedirs(work, exist_ok=True)
    sc = branch.build_script(g["path"], g["map"], g["team_id"])
    pup = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp"), mode="record")
    loc = {}
    for tag in TAGS:
        ours = os.path.join(UP, FOLD[tag])
        a, b = (ours, pup) if g["seat"] == "A" else (pup, ours)
        loc[tag] = os.path.join(work, tag + ".replay26")
        cmd = [common.FCODE, "run", a, b, "maps/%s.map26" % g["map"], "--seed", str(g["seed"]), "--tle", "10", "--json",
               "--replay", loc[tag]]
        p = subprocess.run(cmd, cwd=common.ROOT, capture_output=True, text=True)
        if p.returncode != 0:
            print("EXIT %d fcode run %s %s: %s" % (p.returncode, g["gid"], tag, (p.stderr or p.stdout)[-200:]), flush=True)
            res["error"] = "run failed"
            return res
        open(os.path.join(work, tag + ".err"), "w").write(p.stderr)
        fid = branch.fidelity(g["path"], loc[tag])
        res[tag + "_first_divergence"] = fid["first_divergence"]
        res[tag + "_result"] = [fid["result_server"], fid["result_local"], fid["rounds_server"], fid["rounds_local"]]
        res[tag + "_diag_lines"] = sum(1 for l in p.stderr.splitlines() if l.startswith("DIAG "))
        res[tag + "_v3err"] = sum(1 for l in p.stderr.splitlines() if l.startswith("V3ERR"))
    fb = branch.fidelity(loc["plain"], loc["instr"])
    res["instr_vs_plain_first_divergence"] = fb["first_divergence"]
    json.dump(res, open(os.path.join(HERE, "runs", g["gid"] + ".json"), "w"), indent=1)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    gs, _ = common.load9()
    gs = [g for g in gs if g["arm"] == "holdn" and os.path.isfile(g["path"])]
    os.makedirs(os.path.join(HERE, "runs"), exist_ok=True)
    print("$ UP=$S/diag/up python3 -I %s --jobs %d (%d games)" % (os.path.relpath(__file__, common.ROOT), a.jobs, len(gs)), flush=True)
    with mp.Pool(a.jobs) as pool:
        for r in pool.imap_unordered(one, gs):
            print("%s %-12s %-8s seat %s: %s plain_div=%s instr_div=%s instr_vs_plain=%s diag=%s v3err=%s/%s" % (
                r["gid"][:8] + r["gid"][-2:], r["team"][:12], r["map"], r["seat"], r.get("refused") or r.get("error") or "ok",
                r.get("plain_first_divergence"), r.get("instr_first_divergence"), r.get("instr_vs_plain_first_divergence"),
                r.get("instr_diag_lines"), r.get("plain_v3err"), r.get("instr_v3err")), flush=True)


if __name__ == "__main__":
    main()
