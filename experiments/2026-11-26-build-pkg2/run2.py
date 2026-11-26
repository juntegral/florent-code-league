"""Server-game reruns of the package-2 build (docs/build-pkg2-2026-11-26.md, checks 2-6): the 35 argument-9 server games of the
v20 holdn window (record puppet of the opponent, the server's seat and mapSeed, --tle 10; held-out games and the forbidden maps
refused before anything is decoded: common9.load9 asserts the map, Holdout.why on both team ids; runon.py / cf.py of
experiments/2026-11-26-build-pkg1b are the pattern). Folders from mkup.py (UPSS, default $S/up):
  off      (BASE26 + MARK, every package switch off) record run: check 2 (the same game as the server's) and CPU off;
  pkg2log, baselog, nom2log (PKG2, PKG2_BASE, PKG2_NOM2 + MARK + LOG) record runs: r_div(arm) = the first round whose state
           (entities, team values, the 16-slot store; no mask) differs from the server game (rdiv10.raw_first_div);
  pair "p" = pkg2log vs baselog (check 3, the counts of check 5) and pair "g" = nom2log vs baselog (check 4, the (ㄱ) tool of
           argument 11 13.3): FROM = min of the two arms' r_div - 1 (None: neither arm leaves the server game, the record runs
           are the pair); both arms play the react puppet from FROM (PUPPET_REACT_FROM = FROM, rounds <= FROM replay the record),
           so they stand before the same puppet until they differ; r_part = their first differing round;
  pkg2     (the upload folder) the same run as pkg2log's counted one: CPU on, and the log copy must play the same (debug.log and
           debug.report change nothing a unit does).
The first `DL pkg2` stderr line of every log run (any kind, and the first that acts: ring mine / ring job / mine_yield /
rekill open) is kept. Writes runs/<gid>.json; replays and stderr in scratch WORK/<gid>/.
  UPSS=<folders> python3 -I experiments/2026-11-26-build-pkg2/run2.py [--jobs 2] [--only gid_prefix ...]
Failed commands print EXIT n."""
import argparse, json, multiprocessing as mp, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg9-material"))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-26-arg9b-material"))
import common9 as common  # noqa: E402  (chdir ROOT)
import branch, decode  # noqa: E402
import rdiv10  # noqa: E402

UPSS = os.environ.get("UPSS") or os.path.join(common.SCRATCH, "pkg2", "up")
WORK = os.path.join(common.SCRATCH, "pkg2", "srv")
RX = re.compile(r"^DL pkg2 (\S+(?: (?:start|head|job|mine|pause|end|open|skip))?) r(\d+) ")
ACTS = ("ring mine", "ring job", "mine_yield", "rekill open")
PAIRS = (("p", "pkg2log", "baselog"), ("g", "nom2log", "baselog"))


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


def cpu(loc, seat):
    us, tle = cpu_ours(loc, seat)
    return {"turns": len(us), "p50": pct(us, 0.5), "p99": pct(us, 0.99), "max": max(us) if us else None, "tle": tle}


def first_lines(err):
    any_, act = None, None
    for l in err.splitlines():
        m = RX.match(l)
        if not m:
            continue
        r = int(m.group(2))
        if any_ is None:
            any_ = [r, m.group(1)]
        if act is None and m.group(1) in ACTS:
            act = [r, m.group(1)]
        if act is not None:
            break
    return {"any": any_, "act": act}


def play(g, tag, opp, work, name, env=None):
    """One game (cached: a finished run is not played again). Returns (replay path, stderr text) or (None, None)."""
    loc = os.path.join(work, name + ".replay26")
    err = loc[:-len(".replay26")] + ".err"
    done = loc[:-len(".replay26")] + ".done"
    if os.path.isfile(done) and os.path.isfile(loc):
        return loc, open(err).read()
    ours = os.path.join(UPSS, tag)
    a, b = (ours, opp) if g["seat"] == "A" else (opp, ours)
    cmd = [common.FCODE, "run", a, b, "maps/%s.map26" % g["map"], "--seed", str(g["seed"]), "--tle", "10", "--json", "--replay", loc]
    e = dict(os.environ)
    e.pop("PUPPET_REACT_FROM", None)
    if env:
        e.update(env)
    p = subprocess.run(cmd, cwd=common.ROOT, capture_output=True, text=True, env=e)
    open(err, "w").write(p.stderr)
    if p.returncode != 0:
        print("EXIT %d fcode run %s %s: %s" % (p.returncode, g["gid"], name, (p.stderr or p.stdout)[-200:]), flush=True)
        return None, None
    open(done, "w").write("1")
    return loc, p.stderr


def v3err(err):
    return sum(1 for l in err.splitlines() if l.startswith("V3ERR"))


def report_errors(err):
    n = 0
    for l in err.splitlines():
        if l.startswith("V3 "):
            try:
                n = max(n, json.loads(l[3:]).get("errors", 0))
            except ValueError:
                pass
    return n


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
    srv = branch.state_rows(g["path"])[0]
    # check 2: off record run
    loc, err = play(g, "off", pr, work, "off")
    if loc is None:
        res["error"] = "off run failed"
        return res
    fid = branch.fidelity(g["path"], loc)
    res["off"] = {"first_divergence": fid["first_divergence"], "result": [fid["result_server"], fid["result_local"]],
                  "rounds": [fid["rounds_server"], fid["rounds_local"]], "cpu": cpu(loc, g["seat"]), "v3err": v3err(err)}
    rec, rdiv, rows = {}, {}, {}
    for tag in ("pkg2log", "baselog", "nom2log"):
        loc, err = play(g, tag, pr, work, "rec_" + tag)
        if loc is None:
            res["error"] = "record run failed " + tag
            return res
        rows[("rec", tag)] = branch.state_rows(loc)[0]
        rdiv[tag] = rdiv10.raw_first_div(srv, rows[("rec", tag)])
        rec[tag] = {"r_div": rdiv[tag], "first": first_lines(err), "v3err": v3err(err), "rounds": len(rows[("rec", tag)])}
    res["rec"] = rec
    res["pairs"] = {}
    for name, ta, tb in PAIRS:
        ds = [d for d in (rdiv[ta], rdiv[tb]) if d is not None]
        pp = {"arm": ta, "ref": tb, "r_div_arm": rdiv[ta], "r_div_ref": rdiv[tb]}
        if not ds:
            pp["react_from"] = None
            pp["r_part"] = None
            pp["arm_run"] = "rec_" + ta
            pp["ref_run"] = "rec_" + tb
            pp["arm_first"] = rec[ta]["first"]
        else:
            frm = min(ds) - 1
            env = {"PUPPET_REACT_FROM": str(frm)}
            la, ea = play(g, ta, pq, work, "react_%s_%d" % (ta, frm), env)
            lb, eb = play(g, tb, pq, work, "react_%s_%d" % (tb, frm), env)
            if la is None or lb is None:
                res["error"] = "react run failed " + name
                return res
            ra, rb = branch.state_rows(la)[0], branch.state_rows(lb)[0]
            pp["react_from"] = frm
            pp["r_part"] = rdiv10.raw_first_div(ra, rb)
            pp["arm_run"] = "react_%s_%d" % (ta, frm)
            pp["ref_run"] = "react_%s_%d" % (tb, frm)
            pp["arm_first"] = first_lines(ea)
            pp["v3err"] = [v3err(ea), v3err(eb)]
            pp["report_errors"] = [report_errors(ea), report_errors(eb)]
            pp["rounds"] = [len(ra), len(rb)]
        res["pairs"][name] = pp
    # the upload folder on the counted pkg2 run
    pp = res["pairs"]["p"]
    if pp["react_from"] is None:
        loc, err = play(g, "pkg2", pr, work, "plain_rec")
        counted = os.path.join(work, "rec_pkg2log.replay26")
    else:
        loc, err = play(g, "pkg2", pq, work, "plain_react_%d" % pp["react_from"], {"PUPPET_REACT_FROM": str(pp["react_from"])})
        counted = os.path.join(work, pp["arm_run"] + ".replay26")
    if loc is None:
        res["error"] = "plain run failed"
        return res
    f2 = branch.fidelity(counted, loc)
    res["on"] = {"plain_vs_log_first_divergence": f2["first_divergence"], "rounds": [f2["rounds_server"], f2["rounds_local"]],
                 "cpu": cpu(loc, g["seat"]), "v3err_plain": v3err(err)}
    os.makedirs(os.path.join(HERE, "runs"), exist_ok=True)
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
    print("$ UPSS=$S/up python3 -I %s --jobs %d%s (%d games)" % (os.path.relpath(__file__, common.ROOT), a.jobs,
          " --only " + " ".join(a.only) if a.only else "", len(gs)), flush=True)
    with mp.Pool(a.jobs) as pool:
        for r in pool.imap_unordered(one, gs):
            o = r.get("off") or {}
            n = r.get("on") or {}
            ps = r.get("pairs") or {}
            print("%s %-12s %-8s seat %s: %s off_div=%s off_res_same=%s r_div=%s %s plain_vs_log=%s off_p99=%s on_p99=%s on_max=%s" % (
                r["gid"][:8] + r["gid"][-2:], r["team"][:12], r["map"], r["seat"], r.get("refused") or r.get("error") or "ok",
                o.get("first_divergence"), (o.get("result") or [0, 1])[0] == (o.get("result") or [0, 1])[1] and len(set(o.get("rounds") or [0, 1])) == 1,
                {k: v["r_div"] for k, v in (r.get("rec") or {}).items()},
                " ".join("%s: from=%s r_part=%s first=%s" % (k, v.get("react_from"), v.get("r_part"), v.get("arm_first")) for k, v in ps.items()),
                n.get("plain_vs_log_first_divergence"), (o.get("cpu") or {}).get("p99"), (n.get("cpu") or {}).get("p99"),
                (n.get("cpu") or {}).get("max")), flush=True)


if __name__ == "__main__":
    main()
