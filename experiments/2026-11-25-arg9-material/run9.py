"""Task 1 and the fire points: warm reproduction of every argument-9 server game with its own uploaded folder (scratch up9/<window>), the
opponent as a record-mode puppet of the server replay, same seats, the game's mapSeed, --tle 10; fidelity = branch.fidelity(server, local).
Then the same game with the diagnostic copy (<window>_log: only main.py gets debug.log; the fold copy also prints a FOLDDBG stderr line per
core round) for the bot's own V3LOG lines, and its fidelity against the server game. DL lines read with the uploaded folder's params.py.
  python3 -I experiments/2026-11-25-arg9-material/run9.py [--jobs 4] [--only gid_prefix ...]
Writes runs/<gid>.json; replays and stderr stay in scratch (WORK9/<gid>). Failed commands print EXIT n."""
import argparse, json, multiprocessing as mp, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common9 as common
import branch, dl_decode

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "runs")
UPLOG = os.path.join(common.WORK9, "up")


def run(a, b, g, loc, env=None):
    cmd = [common.FCODE, "run", a, b, "maps/%s.map26" % g["map"], "--seed", str(g["seed"]), "--tle", "10", "--json", "--replay", loc]
    e = dict(os.environ)
    if env:
        e.update(env)
    p = subprocess.run(cmd, cwd=common.ROOT, capture_output=True, text=True, env=e)
    if p.returncode != 0:
        print("EXIT %d fcode run %s: %s" % (p.returncode, g["gid"], (p.stderr or p.stdout)[-200:]), flush=True)
    return p, " ".join(cmd)


def one(g):
    res = {"gid": g["gid"], "arm": g["arm"], "team": g["team"], "map": g["map"], "seat": g["seat"], "seed": g["seed"], "match": g["match_id"]}
    if g["holdout"]:
        res["refused"] = "holdout " + g["holdout"]; return res
    work = os.path.join(common.WORK9, g["gid"]); os.makedirs(work, exist_ok=True)
    sc = branch.build_script(g["path"], g["map"], g["team_id"])
    pup = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp"), mode="record")
    ours = os.path.join(common.UP9, common.UPDIR9[g["arm"]])
    a, b = (ours, pup) if g["seat"] == "A" else (pup, ours)
    loc = os.path.join(work, "local.replay26")
    t = time.time()
    p, cmd = run(a, b, g, loc)
    res["cmd"] = cmd
    if p.returncode != 0:
        res["error"] = "run failed"; return res
    fid = branch.fidelity(g["path"], loc)
    res["fidelity"] = {"first_divergence": fid["first_divergence"], "diff": (fid["diff"] or [])[:3],
                       "server": fid["result_server"], "local": fid["result_local"], "rounds_server": fid["rounds_server"], "rounds_local": fid["rounds_local"]}
    d = dl_decode.read(loc, common.PARAMS9[g["arm"]], g["seat"])
    oth = {}
    for r in d["lines"]:
        k = "%s/%s/%s" % (r["decision"], r["method"], r["chosen"])
        oth[k] = oth.get(k, 0) + 1
    res["dl_counts"] = oth
    res["dl"] = [[r["turn"], r["round"], r["unit"], r["id"], [r["x"], r["y"]], r["decision"], r["method"], r["chosen"]] for r in sorted(d["lines"], key=lambda r: (r["turn"], r["id"]))]
    # diagnostic copy
    if g["arm"] != "base":
        ours2 = os.path.join(UPLOG, g["arm"] + "_log")
        a, b = (ours2, pup) if g["seat"] == "A" else (pup, ours2)
        loc2 = os.path.join(work, "armlog.replay26")
        p2, cmd2 = run(a, b, g, loc2)
        open(os.path.join(work, "armlog.err"), "w").write(p2.stderr)
        fid2 = branch.fidelity(g["path"], loc2)
        res["log_cmd"] = cmd2
        res["log_exit"] = p2.returncode
        res["log_fidelity_first_divergence"] = fid2["first_divergence"]
        res["log_err_bytes"] = len(p2.stderr)
    res["sec"] = round(time.time() - t, 1)
    json.dump(res, open(os.path.join(OUT, g["gid"] + ".json"), "w"), indent=1)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*"); ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    gs, _ = common.load9()
    if a.only:
        gs = [g for g in gs if any(g["gid"].startswith(o) for o in a.only)]
    os.makedirs(OUT, exist_ok=True)
    gs = [g for g in gs if not os.path.isfile(os.path.join(OUT, g["gid"] + ".json")) and os.path.isfile(g["path"])]
    print("$ python3 -I experiments/2026-11-25-arg9-material/run9.py (%d games to run)" % len(gs), flush=True)
    with mp.Pool(a.jobs) as pool:
        for r in pool.imap_unordered(one, gs):
            print("%s %-5s %-12s %-8s seat %s: %s div=%s logdiv=%s dl=%s sec=%s" % (r["gid"][:8] + r["gid"][-2:], r["arm"], r["team"][:12], r["map"], r["seat"],
                  r.get("refused") or r.get("error") or "ok", (r.get("fidelity") or {}).get("first_divergence"), r.get("log_fidelity_first_divergence"),
                  sum((r.get("dl_counts") or {}).values()), r.get("sec")), flush=True)

if __name__ == "__main__":
    main()
