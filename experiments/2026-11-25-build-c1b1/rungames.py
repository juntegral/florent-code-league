"""Rerun the arg8 C1/B1 fire games (local reproductions: record puppet of the opponent from the server arm replay,
server seat and mapSeed, --tle 10) with a given upload folder. Keeps stderr (V3LOG) and the replay in scratch.
  python3 -I experiments/2026-11-25-build-c1b1/rungames.py TAG FOLDER --arm hold|ring [--only gid_prefix ...] [--jobs 4]
Output: WORK/<gid>/<TAG>.err, <TAG>.replay26; one line per game (exit, fidelity vs server arm game, seconds).
Failed commands print EXIT n."""
import argparse, json, multiprocessing as mp, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg8-material"))
import common, branch


def one(a):
    g, tag, folder = a
    work = os.path.join(common.WORK, g["gid"])
    opp = os.path.join(work, "opp")
    x, y = (folder, opp) if g["seat"] == "A" else (opp, folder)
    loc = os.path.join(work, tag + ".replay26")
    cmd = [common.FCODE, "run", x, y, "maps/%s.map26" % g["map"], "--seed", str(g["seed"]), "--tle", "10", "--json", "--replay", loc]
    t = time.time()
    p = subprocess.run(cmd, cwd=common.ROOT, capture_output=True, text=True)
    sec = round(time.time() - t, 1)
    open(os.path.join(work, tag + ".err"), "w").write(p.stderr)
    if p.returncode:
        print("EXIT %d %s %s" % (p.returncode, g["gid"], p.stderr[-300:]), flush=True)
        return g, None, sec, p.returncode
    fid = branch.fidelity(g["path"], loc)
    return g, fid["first_divergence"], sec, 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("tag"); ap.add_argument("folder"); ap.add_argument("--arm", required=True)
    ap.add_argument("--only", nargs="*"); ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    gs, _ = common.load()
    MAT = common.HERE
    sel = []
    for g in gs:
        if g["arm"] != a.arm or g["holdout"]:
            continue
        f = os.path.join(MAT, "fires", g["gid"] + ".json")
        if not os.path.isfile(f) or not json.load(open(f)).get("fires"):
            continue
        if a.only and not any(g["gid"].startswith(o) for o in a.only):
            continue
        sel.append(g)
    sel.sort(key=lambda g: g["gid"])
    print("$ python3 -I experiments/2026-11-25-build-c1b1/rungames.py %s %s --arm %s (%d games)" % (a.tag, a.folder, a.arm, len(sel)), flush=True)
    with mp.Pool(a.jobs) as pool:
        for g, fd, sec, rc in pool.imap_unordered(one, [(g, a.tag, a.folder) for g in sel]):
            print("%s %-10s %-8s seat %s exit %d first_divergence_vs_server %s sec %s" % (g["gid"], g["team"][:10], g["map"], g["seat"], rc, fd, sec), flush=True)
