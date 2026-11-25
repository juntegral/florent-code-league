"""Server-game reruns of this build: the argument-9 server games of one window (record puppet of the opponent, the server's
seat and mapSeed, --tle 10; as experiments/2026-11-25-arg9-material/run9.py) with a folder of the new build instead of the
folder that was uploaded. Never the held-out games or the eight forbidden maps (common9.load9 refuses; the maps are asserted).
  python3 -I experiments/2026-11-25-build-b1e3fix/runb.py ARM [--jobs 4]      ARM in ring | fold | holdn | ringbase | foldbase
Folder: $UP10/<base|ring|fold> (ring -> ring, fold -> fold, holdn -> base). Writes runs_<ARM>/<gid>.json (fidelity vs the server
replay, DL lines read with the folder's params.py, V3LOG stderr kept in scratch). Failed commands print EXIT n."""
import argparse, json, multiprocessing as mp, os, subprocess, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "2026-11-25-arg9-material"))
import common9 as common
import branch, dl_decode

HERE = os.path.dirname(os.path.abspath(__file__))
UP10 = os.environ.get("UP10") or os.path.join(common.SCRATCH, "up10")
WORK = os.path.join(common.SCRATCH, "b1e3fix")
FOLDER = {"ring": "ring", "fold": "fold", "holdn": "base", "ringbase": "base", "foldbase": "base"}
LOGFOLDER = {"ring": "ring_log", "fold": "fold_log", "holdn": "base_log", "ringbase": "base_log", "foldbase": "base_log"}
GAMES = {"ringbase": "ring", "foldbase": "fold"}     # the server games of that window, run with the BASE20 folder (the pair of the arm)
ARM = None


def one(g):
    out = os.path.join(HERE, "runs_" + ARM)
    res = {"gid": g["gid"], "team": g["team"], "map": g["map"], "seat": g["seat"], "seed": g["seed"], "match": g["match_id"]}
    assert g["map"] not in common.FORBID
    if g["holdout"]:
        res["refused"] = "holdout " + g["holdout"]; return res
    work = os.path.join(WORK, ARM, g["gid"]); os.makedirs(work, exist_ok=True)
    sc = branch.build_script(g["path"], g["map"], g["team_id"])
    pup = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp"), mode="record")
    t = time.time()
    for tag, folder in (("local", FOLDER[ARM]), ("armlog", LOGFOLDER[ARM])):
        ours = os.path.join(UP10, folder)
        if not os.path.isdir(ours):
            continue
        a, b = (ours, pup) if g["seat"] == "A" else (pup, ours)
        loc = os.path.join(work, tag + ".replay26")
        cmd = [common.FCODE, "run", a, b, "maps/%s.map26" % g["map"], "--seed", str(g["seed"]), "--tle", "10", "--json", "--replay", loc]
        p = subprocess.run(cmd, cwd=common.ROOT, capture_output=True, text=True)
        if p.returncode != 0:
            print("EXIT %d fcode run %s %s: %s" % (p.returncode, g["gid"], tag, (p.stderr or p.stdout)[-200:]), flush=True)
            res["error"] = "run failed"; return res
        open(os.path.join(work, tag + ".err"), "w").write(p.stderr)
        fid = branch.fidelity(g["path"], loc)
        res[tag + "_cmd"] = " ".join(cmd)
        res[tag + "_first_divergence"] = fid["first_divergence"]
        res[tag + "_result"] = [fid["result_server"], fid["result_local"], fid["rounds_server"], fid["rounds_local"]]
        if tag == "local":
            d = dl_decode.read(loc, os.path.join(UP10, FOLDER[ARM], "params.py"), g["seat"])
            res["dl"] = [[r["turn"], r["round"], r["unit"], r["id"], [r["x"], r["y"]], r["decision"], r["method"], r["chosen"]]
                         for r in sorted(d["lines"], key=lambda r: (r["turn"], r["id"]))]
    res["sec"] = round(time.time() - t, 1)
    json.dump(res, open(os.path.join(out, g["gid"] + ".json"), "w"), indent=1)
    return res


def main():
    global ARM
    ap = argparse.ArgumentParser(); ap.add_argument("arm"); ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args(); ARM = a.arm
    gs, _ = common.load9()
    gs = [g for g in gs if g["arm"] == GAMES.get(ARM, ARM) and os.path.isfile(g["path"])]
    os.makedirs(os.path.join(HERE, "runs_" + ARM), exist_ok=True)
    print("$ python3 -I %s %s --jobs %d (%d games)" % (os.path.relpath(__file__, common.ROOT), ARM, a.jobs, len(gs)), flush=True)
    with mp.Pool(a.jobs) as pool:
        for r in pool.imap_unordered(one, gs):
            print("%s %-12s %-8s seat %s: %s div=%s logdiv=%s dl=%d sec=%s" % (r["gid"][:8] + r["gid"][-2:], r["team"][:12], r["map"], r["seat"],
                  r.get("refused") or r.get("error") or "ok", r.get("local_first_divergence"), r.get("armlog_first_divergence"), len(r.get("dl", [])), r.get("sec")), flush=True)

if __name__ == "__main__":
    main()
