"""Server-game reruns of the R1 cleanup build: the 35 argument-9 server games of the v20 holdn window (record puppet of the
opponent, the server's seat and mapSeed, --tle 10; as experiments/2026-11-26-build-stateslot/runss.py, base part only) with the
upload-shaped folder of mkup.py (`base26` = main_base26.py = BASE26 + MARK). Held-out games and the eight forbidden maps are
refused before anything is decoded (common9.load9 asserts the map, Holdout.why on both team ids).
  UPSS=<folders> python3 -I experiments/2026-11-26-build-r1clean/runss.py [--jobs 2]
Writes runs/<gid>.json: fidelity of base26 vs the server replay (first divergence, result and rounds of server and local) and
our per-turn CPU (all our unit turns: p50, p99, max, timed-out turns). Failed commands print EXIT n."""
import argparse, json, multiprocessing as mp, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg9-material"))
import common9 as common  # noqa: E402  (chdir ROOT)
import branch, decode  # noqa: E402

UPSS = os.environ.get("UPSS") or os.path.join(common.SCRATCH, "ss", "up26")
WORK = os.path.join(common.SCRATCH, "ss", "srv26")


def cpu_ours(path, seat):
    """Our unit turns' exec_time_us (every bot_output of a unit of our team) and timed-out turns."""
    d = decode.decode(path, True)
    team = {lf["id"]: lf["team"] for lf in d["lifetimes"]}
    us, tle = [], 0
    for turn in decode.read_replay(path).get("turns", []):
        for u in turn.get("updates", []):
            bo = u.get("bot_output")
            if bo is not None and team.get(bo.get("id", 0)) == seat:
                us.append(bo.get("exec_time_us", 0))
                tle += 1 if bo.get("tled") else 0
    return us, tle


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))] if xs else None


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
    for tag in ("base26",):
        ours = os.path.join(UPSS, tag)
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
        res["first_divergence"] = fid["first_divergence"]
        res["result"] = [fid["result_server"], fid["result_local"], fid["rounds_server"], fid["rounds_local"]]
        us, tle = cpu_ours(loc[tag], g["seat"])
        res["cpu"] = {"turns": len(us), "p50": pct(us, 0.5), "p99": pct(us, 0.99), "max": max(us) if us else None, "tle": tle}
        res["v3err"] = sum(1 for l in p.stderr.splitlines() if l.startswith("V3ERR"))
    json.dump(res, open(os.path.join(HERE, "runs", g["gid"] + ".json"), "w"), indent=1)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    gs, _ = common.load9()
    gs = [g for g in gs if g["arm"] == "holdn" and os.path.isfile(g["path"])]
    os.makedirs(os.path.join(HERE, "runs"), exist_ok=True)
    print("$ UPSS=$S/up26 python3 -I %s --jobs %d (%d games)" % (os.path.relpath(__file__, common.ROOT), a.jobs, len(gs)), flush=True)
    with mp.Pool(a.jobs) as pool:
        for r in pool.imap_unordered(one, gs):
            print("%s %-12s %-8s seat %s: %s div=%s result=%s v3err=%s p99=%s max=%s tle=%s" % (
                r["gid"][:8] + r["gid"][-2:], r["team"][:12], r["map"], r["seat"], r.get("refused") or r.get("error") or "ok",
                r.get("first_divergence"), r.get("result"), r.get("v3err"), (r.get("cpu") or {}).get("p99"),
                (r.get("cpu") or {}).get("max"), (r.get("cpu") or {}).get("tle")), flush=True)


if __name__ == "__main__":
    main()
