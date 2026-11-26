"""Identity and fire points: warm reproduction of every server game of the three arms (windows 23 ring, 24 fold, 25 relay) with the uploaded folder
(scratch up10/<arm>, hashes in mklogcopies10_log.txt), the opponent a record-mode puppet of the server replay, same seat, the game's mapSeed,
--tle 10. fidelity = branch.fidelity(server, local) (FULL state: entities, team values, store; NOT the masked r_div of cf10.py).
Then the same game with the diagnostic copy (ring_log / fold_log: debug.log, fold also FOLDDBG; relay: relay_report = REPORT, R3S lines) for the
bot's own stderr lines and its fidelity against the server game. DL lines are read with the uploaded folder's params.py.
  python3 -I experiments/2026-11-26-arg9b-material/run10.py [--jobs 4] [--only gid_prefix ...] [--force]
Writes runs/<gid>.json; replays and stderr stay in scratch (WORK10/<gid>). Failed commands print EXIT n."""
import argparse, json, multiprocessing as mp, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common10 as common
import branch, dl_decode, decode

HERE = common.HERE
OUT = os.path.join(HERE, "runs")
DIAG = {"ring": "ring_log", "fold": "fold_log", "relay": "relay_report"}


def run(a, b, g, loc):
    cmd = [common.FCODE, "run", a, b, "maps/%s.map26" % g["map"], "--seed", str(g["seed"]), "--tle", "10", "--json", "--replay", loc]
    p = subprocess.run(cmd, cwd=common.ROOT, capture_output=True, text=True)
    if p.returncode != 0:
        print("EXIT %d fcode run %s: %s" % (p.returncode, g["gid"], (p.stderr or p.stdout)[-200:]), flush=True)
    return p, " ".join(cmd)


def one(g):
    res = {"gid": g["gid"], "arm": g["arm"], "team": g["team"], "map": g["map"], "seat": g["seat"], "seed": g["seed"], "match": g["match_id"]}
    assert g["map"] not in common.SEEN_FORBID
    if g["holdout"]:
        res["refused"] = "holdout " + g["holdout"]; return res
    work = os.path.join(common.WORK10, g["gid"]); os.makedirs(work, exist_ok=True)
    sc = branch.build_script(g["path"], g["map"], g["team_id"])
    pup = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp"), mode="record")
    t = time.time()
    for tag, folder in (("plain", os.path.join(common.UP10, g["arm"])), ("diag", os.path.join(common.UPLOG, DIAG[g["arm"]]) if g["arm"] != "relay" else os.path.join(common.UP10, "relay_report"))):
        a, b = (folder, pup) if g["seat"] == "A" else (pup, folder)
        loc = os.path.join(work, ("local" if tag == "plain" else "diag") + ".replay26")
        p, cmd = run(a, b, g, loc)
        res["cmd_" + tag] = cmd
        if p.returncode != 0:
            res["error"] = tag + " run failed"; return res
        if tag == "diag":
            open(os.path.join(work, "diag.err"), "w").write(p.stderr)
        fid = branch.fidelity(g["path"], loc)
        res[tag + "_fidelity"] = {"first_divergence": fid["first_divergence"], "diff": (fid["diff"] or [])[:3], "server": fid["result_server"], "local": fid["result_local"],
                                  "rounds_server": fid["rounds_server"], "rounds_local": fid["rounds_local"]}
        D = decode.decode(loc, False)
        res[tag + "_max_exec_us"] = D["result"]["max_exec_us"][g["seat"]]
        if tag == "plain":
            d = dl_decode.read(loc, os.path.join(common.UP10, g["arm"], "params.py"), g["seat"])
            res["dl"] = [[r["turn"], r["round"], r["unit"], r["id"], [r["x"], r["y"]], r["decision"], r["method"], r["chosen"]] for r in sorted(d["lines"], key=lambda r: (r["turn"], r["id"]))]
            oth = {}
            for r in res["dl"]:
                k = "%s/%s/%s" % (r[5], r[6], r[7]); oth[k] = oth.get(k, 0) + 1
            res["dl_counts"] = oth
    res["sec"] = round(time.time() - t, 1)
    json.dump(res, open(os.path.join(OUT, g["gid"] + ".json"), "w"), indent=1)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*"); ap.add_argument("--jobs", type=int, default=4); ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    gs, _ = common.load10()
    if a.only:
        gs = [g for g in gs if any(g["gid"].startswith(o) for o in a.only)]
    os.makedirs(OUT, exist_ok=True)
    gs = [g for g in gs if (a.force or not os.path.isfile(os.path.join(OUT, g["gid"] + ".json"))) and os.path.isfile(g["path"])]
    print("$ python3 -I experiments/2026-11-26-arg9b-material/run10.py (%d games)" % len(gs), flush=True)
    with mp.Pool(a.jobs) as pool:
        for r in pool.imap_unordered(one, gs):
            print("%s %-6s %-12s %-8s seat %s: %s plain_div=%s diag_div=%s dl=%s sec=%s" % (r["gid"][:8] + r["gid"][-2:], r["arm"], r["team"][:12], r["map"], r["seat"],
                  r.get("refused") or r.get("error") or "ok", (r.get("plain_fidelity") or {}).get("first_divergence"), (r.get("diag_fidelity") or {}).get("first_divergence"),
                  sum((r.get("dl_counts") or {}).values()), r.get("sec")), flush=True)

if __name__ == "__main__":
    main()
