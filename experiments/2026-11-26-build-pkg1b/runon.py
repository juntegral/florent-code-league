"""Server-game reruns of the PKG1 build: the 35 argument-9 server games of the v20 holdn window (record puppet of the opponent, the
server's seat and mapSeed, --tle 10; held-out games and the eight forbidden maps refused before anything is decoded: common9.load9
asserts the map, Holdout.why on both team ids). Folders from mkup.py (UPSS, default $S/up):
  off     (P1 off) record run: fidelity vs the server game (check 2) and CPU;
  pkg1log (P1 on, + LOG) record run: r_div = the first round whose state (entities, team values, the 16-slot store; no mask)
          differs from the server game (rdiv10.raw_first_div), and the first `DL commit relay` line of the run;
          if r_div: react run (puppet mode react, PUPPET_REACT_FROM = r_div - 1, as experiments/2026-11-26-arg9b-material/cf10.py):
          the on-arm game whose lines count.py counts;
  pkg1    (P1 on, the upload folder) the same run as the counted one (react from r_div - 1, or record when r_div is None): CPU, and
          its fidelity against the pkg1log run (debug.log and debug.report must not change what a unit does).
  UPSS=<folders> python3 -I experiments/2026-11-26-build-pkg1b/runon.py [--jobs 2] [--only gid_prefix ...]
Writes runs/<gid>.json; replays and stderr in scratch WORK/<gid>/. Failed commands print EXIT n."""
import argparse, json, multiprocessing as mp, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg9-material"))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-26-arg9b-material"))
import common9 as common  # noqa: E402  (chdir ROOT)
import branch, decode  # noqa: E402
import rdiv10  # noqa: E402

UPSS = os.environ.get("UPSS") or os.path.join(common.SCRATCH, "pkg1b", "up")
WORK = os.path.join(common.SCRATCH, "pkg1b", "srv")
RX = re.compile(r"^DL commit relay (\w+) r(\d+) ")
RXG = re.compile(r"^DL commit claim ghost (skip|defer) ore=\((\d+),(\d+)\)(?: w=(\d+))? r=(\d+)")


def cpu_ours(path, seat):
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


def run(g, tag, opp, loc, env=None):
    ours = os.path.join(UPSS, tag)
    a, b = (ours, opp) if g["seat"] == "A" else (opp, ours)
    cmd = [common.FCODE, "run", a, b, "maps/%s.map26" % g["map"], "--seed", str(g["seed"]), "--tle", "10", "--json", "--replay", loc]
    e = dict(os.environ)
    e.pop("PUPPET_REACT_FROM", None)
    if env:
        e.update(env)
    p = subprocess.run(cmd, cwd=common.ROOT, capture_output=True, text=True, env=e)
    open(loc[:-len(".replay26")] + ".err", "w").write(p.stderr)
    if p.returncode != 0:
        print("EXIT %d fcode run %s %s: %s" % (p.returncode, g["gid"], tag, (p.stderr or p.stdout)[-200:]), flush=True)
    return p


def cpu(loc, seat):
    us, tle = cpu_ours(loc, seat)
    return {"turns": len(us), "p50": pct(us, 0.5), "p99": pct(us, 0.99), "max": max(us) if us else None, "tle": tle}


def one(g):
    res = {"gid": g["gid"], "team": g["team"], "map": g["map"], "seat": g["seat"], "seed": g["seed"]}
    assert g["map"] not in common.FORBID
    if g["holdout"]:
        res["refused"] = "holdout"
        return res
    work = os.path.join(WORK, g["gid"])
    os.makedirs(work, exist_ok=True)
    sc = branch.build_script(g["path"], g["map"], g["team_id"])
    pr = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp"), mode="record")
    pq = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp_react"), mode="react")
    # off: check 2
    loc = os.path.join(work, "off.replay26")
    p = run(g, "off", pr, loc)
    if p.returncode:
        res["error"] = "off run failed"; return res
    fid = branch.fidelity(g["path"], loc)
    res["off"] = {"first_divergence": fid["first_divergence"], "result": [fid["result_server"], fid["result_local"]],
                  "rounds": [fid["rounds_server"], fid["rounds_local"]], "cpu": cpu(loc, g["seat"]),
                  "v3err": sum(1 for l in p.stderr.splitlines() if l.startswith("V3ERR"))}
    # on, record: r_div
    locr = os.path.join(work, "onlog_rec.replay26")
    p = run(g, "pkg1log", pr, locr)
    if p.returncode:
        res["error"] = "on record run failed"; return res
    ra, _ = branch.state_rows(g["path"])
    rb, _ = branch.state_rows(locr)
    r_div = rdiv10.raw_first_div(ra, rb)
    first = {}
    for l in p.stderr.splitlines():
        m = RX.match(l)
        if m and m.group(1) not in first:
            first[m.group(1)] = int(m.group(2))
        m = RXG.match(l)
        if m and "ghost_" + m.group(1) not in first:
            first["ghost_" + m.group(1)] = int(m.group(5))
    res["r_div"] = r_div
    res["first_commit_rec"] = first
    res["rounds_rec"] = len(rb)
    if r_div is None:
        res["counted"] = "onlog_rec"
        mode_env = None
        opp = pr
        plain = os.path.join(work, "on_rec.replay26")
    else:
        loc2 = os.path.join(work, "onlog_react.replay26")
        env = {"PUPPET_REACT_FROM": str(r_div - 1)}
        p = run(g, "pkg1log", pq, loc2, env)
        if p.returncode:
            res["error"] = "on react run failed"; return res
        res["counted"] = "onlog_react"
        res["cmd_react"] = "PUPPET_REACT_FROM=%d" % (r_div - 1)
        mode_env = env
        opp = pq
        plain = os.path.join(work, "on_react.replay26")
    p = run(g, "pkg1", opp, plain, mode_env)
    if p.returncode:
        res["error"] = "on plain run failed"; return res
    f2 = branch.fidelity(os.path.join(work, res["counted"] + ".replay26"), plain)
    res["on"] = {"plain_vs_log_first_divergence": f2["first_divergence"], "rounds": [f2["rounds_server"], f2["rounds_local"]],
                 "result": f2["result_local"], "cpu": cpu(plain, g["seat"]),
                 "v3err_plain": sum(1 for l in p.stderr.splitlines() if l.startswith("V3ERR"))}
    json.dump(res, open(os.path.join(HERE, "runs", g["gid"] + ".json"), "w"), indent=1)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    gs, _ = common.load9()
    gs = [g for g in gs if g["arm"] == "holdn" and os.path.isfile(g["path"])]
    if a.only:
        gs = [g for g in gs if any(g["gid"].startswith(o) for o in a.only)]
    os.makedirs(os.path.join(HERE, "runs"), exist_ok=True)
    print("$ UPSS=$S/up python3 -I %s --jobs %d%s (%d games)" % (os.path.relpath(__file__, common.ROOT), a.jobs,
          " --only " + " ".join(a.only) if a.only else "", len(gs)), flush=True)
    with mp.Pool(a.jobs) as pool:
        for r in pool.imap_unordered(one, gs):
            o = r.get("off") or {}
            n = r.get("on") or {}
            print("%s %-12s %-8s seat %s: %s off_div=%s off_res_same=%s r_div=%s first=%s plain_vs_log=%s off_p99=%s on_p99=%s on_max=%s tle=%s/%s" % (
                r["gid"][:8] + r["gid"][-2:], r["team"][:12], r["map"], r["seat"], r.get("refused") or r.get("error") or "ok",
                o.get("first_divergence"), (o.get("result") or [0, 1])[0] == (o.get("result") or [0, 1])[1] and len(set(o.get("rounds") or [0, 1])) == 1,
                r.get("r_div"), r.get("first_commit_rec"), n.get("plain_vs_log_first_divergence"),
                (o.get("cpu") or {}).get("p99"), (n.get("cpu") or {}).get("p99"), (n.get("cpu") or {}).get("max"),
                (o.get("cpu") or {}).get("tle"), (n.get("cpu") or {}).get("tle")), flush=True)


if __name__ == "__main__":
    main()
