"""Server-game reruns of the package-4 build (docs/build-pkg4-2026-11-27.md; docs/selection-argument-13.md 12.10 10 S1-S3, 12.1
pre-send stop frame, smoke facts): the 35 argument-9 server games of the v20 holdn window (record puppet of the opponent, the
server's seat and mapSeed, --tle 10; held-out games and the forbidden maps refused before anything is decoded: common9.load9
asserts the map, Holdout.why on both team ids; experiments/2026-11-27-build-pkg3/run3.py is the pattern). Folders from mkup.py
(UPSS):
  off        (BASE26 + MARK = PKG4_BASE + MARK) record run: S1 (the same game as the server's: first divergence None, same
             result and rounds) and CPU off;
  baselog    (BASE26 + MARK + LOG) record run: the log copy with the bundle off plays the server game too;
  k1b26log   (PKG4_K1B26 = BASE26 + K1, + LOG) record run: S2 of K1 (= PKG4_NOK2's settings) and S3: r_div = the first round
             whose state (entities, team values, the 16-slot store) differs from the server game (rdiv10.raw_first_div) must be
             None or >= the round of the first `DL pkg4 cover alert`;
  nok1log    (PKG4_NOK1 = BASE26 + K2) record run: S2 of K2 (first `relink alert`);
  pkg4log    (PKG4) record run: r_div >= min(first cover alert, first relink alert); then the counted run: the react puppet
             from FROM = r_div - 1 (PUPPET_REACT_FROM; rounds <= FROM replay the record); pkg4 (upload folder) the same run;
  the (ㄱ) frame of 12.1 / 7.2 (the pre-send stop): k1b26log and baselog both from FROM_g = (k1b26log r_div) - 1 on the react
             puppet (the base's r_div is None: S1); no divergence: the record runs are the counted runs;
  pkg3log, pkg4on3log (PKG3, PKG4_ON3; + LOG) record runs: pkg3log against the PKG3 build's own record run of this game
             (scratch pkg3/srv/<gid>/rec_pkg3log, 9c3b0b9: the PKG3 parts unchanged by this tree) and pkg4on3log against
             pkg3log (first divergence >= the first K alert); then pkg4on3log from its r_div - 1 on the react puppet (smoke).
Writes runs/<gid>.json; replays and stderr in scratch WORK/<gid>/ (the counts read the .err files there).
  FLORENT_SCRATCH=<scratch>/florent UPSS=<folders> python3 -I experiments/2026-11-27-build-pkg4/run4.py [--jobs 2] [--only ...]
Failed commands print EXIT n."""
import argparse, json, multiprocessing as mp, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg9-material"))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-26-arg9b-material"))
import common9 as common  # noqa: E402  (chdir ROOT)
import branch, decode  # noqa: E402
import rdiv10  # noqa: E402

UPSS = os.environ.get("UPSS") or os.path.join(common.SCRATCH, "pkg4", "up")
WORK = os.path.join(common.SCRATCH, "pkg4", "srv")
PKG3SRV = os.path.join(common.SCRATCH, "pkg3", "srv")
RX = re.compile(r"^DL pkg4 (\S+ \S+) r(\d+) ")


def cpu_ours(path, seat):
    d = decode.decode(path, True)
    team = {lf["id"]: lf["team"] for lf in d["lifetimes"]}
    us, core_us, tle = [], [], 0
    cid = core_id(d, seat)
    for turn in decode.read_replay(path).get("turns", []):
        for u in turn.get("updates", []):
            bo = u.get("bot_output")
            if bo is not None and team.get(bo.get("id", 0)) == seat:
                us.append(bo.get("exec_time_us", 0))
                tle += 1 if bo.get("tled") else 0
                if bo.get("id") == cid:
                    core_us.append(bo.get("exec_time_us", 0))
    return us, core_us, tle


def core_id(d, seat):
    for lf in d["lifetimes"]:
        if lf["team"] == seat and lf.get("kind") == "core":
            return lf["id"]
    return None


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))] if xs else None


def cpu(loc, seat):
    us, cu, tle = cpu_ours(loc, seat)
    return {"turns": len(us), "p50": pct(us, 0.5), "p99": pct(us, 0.99), "max": max(us) if us else None, "tle": tle,
            "core_p99": pct(cu, 0.99), "core_max": max(cu) if cu else None}


def firsts(err):
    """First round of every `DL pkg4 <what> <step>` kind."""
    out = {}
    for l in err.splitlines():
        m = RX.match(l)
        if m and m.group(1) not in out:
            out[m.group(1)] = int(m.group(2))
    return out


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
    n, k = {}, {}
    for l in err.splitlines():
        if l.startswith("V3 "):
            try:
                d = json.loads(l[3:])
                n[(d["team"], d["id"])] = d.get("errors", 0)
                k[(d["team"], d["id"])] = d.get("k_errors", 0)
            except ValueError:
                pass
    return sum(n.values()), sum(k.values())


def k_errors_lines(err):
    return sum(1 for l in err.splitlines() if l.startswith("DL pkg4 ") and " error " in l)


def rec_run(g, tag, pr, work, srv_rows):
    loc, err = play(g, tag, pr, work, "rec_" + tag)
    if loc is None:
        return None, None
    rows = branch.state_rows(loc)[0]
    re_, ke = report_errors(err)
    return loc, {"r_div": rdiv10.raw_first_div(srv_rows, rows), "first": firsts(err), "v3err": v3err(err),
                 "report_errors": re_, "k_errors": ke + k_errors_lines(err), "rounds": len(rows)}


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
    loc, err = play(g, "off", pr, work, "off")
    if loc is None:
        res["error"] = "off run failed"
        return res
    fid = branch.fidelity(g["path"], loc)
    res["off"] = {"first_divergence": fid["first_divergence"], "result": [fid["result_server"], fid["result_local"]],
                  "rounds": [fid["rounds_server"], fid["rounds_local"]], "cpu": cpu(loc, g["seat"]), "v3err": v3err(err)}
    rec = {}
    locs = {}
    for tag in ("baselog", "k1b26log", "nok1log", "pkg4log", "pkg3log", "pkg4on3log"):
        loc, info = rec_run(g, tag, pr, work, srv)
        if loc is None:
            res["error"] = "record run failed " + tag
            return res
        rec[tag] = info
        locs[tag] = loc
    # PKG3 parts: this tree's pkg3log against the PKG3 build's own record run; pkg4on3log against pkg3log
    old3 = os.path.join(PKG3SRV, g["gid"], "rec_pkg3log.replay26")
    if os.path.isfile(old3):
        rec["pkg3log"]["vs_old_tree"] = branch.fidelity(old3, locs["pkg3log"])["first_divergence"]
    rows3 = branch.state_rows(locs["pkg3log"])[0]
    rec["pkg4on3log"]["r_div_vs_pkg3"] = rdiv10.raw_first_div(rows3, branch.state_rows(locs["pkg4on3log"])[0])
    res["rec"] = rec
    # PKG4 counted run
    rd = rec["pkg4log"]["r_div"]
    if rd is None:
        res["counted"] = {"run": "rec_pkg4log", "react_from": None, "first": rec["pkg4log"]["first"]}
        loc, err = play(g, "pkg4", pr, work, "plain_rec")
        counted = locs["pkg4log"]
    else:
        frm = rd - 1
        env = {"PUPPET_REACT_FROM": str(frm)}
        la, ea = play(g, "pkg4log", pq, work, "react_pkg4log_%d" % frm, env)
        if la is None:
            res["error"] = "react run failed"
            return res
        re_, ke = report_errors(ea)
        res["counted"] = {"run": "react_pkg4log_%d" % frm, "react_from": frm, "first": firsts(ea), "v3err": v3err(ea),
                          "report_errors": re_, "k_errors": ke + k_errors_lines(ea)}
        loc, err = play(g, "pkg4", pq, work, "plain_react_%d" % frm, env)
        counted = la
    if loc is None:
        res["error"] = "plain run failed"
        return res
    f2 = branch.fidelity(counted, loc)
    res["on"] = {"plain_vs_log_first_divergence": f2["first_divergence"], "rounds": [f2["rounds_server"], f2["rounds_local"]],
                 "cpu": cpu(loc, g["seat"]), "v3err_plain": v3err(err)}
    # the (ㄱ) frame: k1b26log and baselog on the same puppet from the earlier divergence - 1
    rk = rec["k1b26log"]["r_div"]
    rb = rec["baselog"]["r_div"]
    ds = [x for x in (rk, rb) if x is not None]
    if not ds:
        res["giyeok"] = {"react_from": None, "arm": "rec_k1b26log", "base": "rec_baselog"}
    else:
        frm = min(ds) - 1
        env = {"PUPPET_REACT_FROM": str(frm)}
        la, ea = play(g, "k1b26log", pq, work, "react_k1b26log_%d" % frm, env)
        lb, eb = play(g, "baselog", pq, work, "react_baselog_%d" % frm, env)
        if la is None or lb is None:
            res["error"] = "giyeok react failed"
            return res
        res["giyeok"] = {"react_from": frm, "arm": "react_k1b26log_%d" % frm, "base": "react_baselog_%d" % frm,
                         "arm_first": firsts(ea), "arm_v3err": v3err(ea), "base_v3err": v3err(eb),
                         "arm_errors": report_errors(ea)}
    # PKG4 on PKG3: smoke counted run
    r3 = rec["pkg4on3log"]["r_div"]
    if r3 is None:
        res["on3"] = {"run": "rec_pkg4on3log", "react_from": None}
    else:
        frm = r3 - 1
        env = {"PUPPET_REACT_FROM": str(frm)}
        la, ea = play(g, "pkg4on3log", pq, work, "react_pkg4on3log_%d" % frm, env)
        if la is None:
            res["error"] = "on3 react failed"
            return res
        re_, ke = report_errors(ea)
        res["on3"] = {"run": "react_pkg4on3log_%d" % frm, "react_from": frm, "first": firsts(ea), "v3err": v3err(ea),
                      "report_errors": re_, "k_errors": ke + k_errors_lines(ea), "cpu": cpu(la, g["seat"])}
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
    print("$ FLORENT_SCRATCH=$F UPSS=$S/up python3 -I %s --jobs %d%s (%d games)" % (os.path.relpath(__file__, common.ROOT), a.jobs,
          " --only " + " ".join(a.only) if a.only else "", len(gs)), flush=True)
    with mp.Pool(a.jobs) as pool:
        for r in pool.imap_unordered(one, gs):
            o = r.get("off") or {}
            n = r.get("on") or {}
            rec = r.get("rec") or {}
            print("%s %-12s %-8s seat %s: %s off_div=%s off_res_same=%s r_div=%s first_cover=%s first_relink=%s counted=%s plain_vs_log=%s on3_vs_pkg3=%s pkg3_vs_old=%s on_p99=%s on_max=%s" % (
                r["gid"][:8] + r["gid"][-2:], r["team"][:12], r["map"], r["seat"], r.get("refused") or r.get("error") or "ok",
                o.get("first_divergence"), (o.get("result") or [0, 1])[0] == (o.get("result") or [0, 1])[1] and len(set(o.get("rounds") or [0, 1])) == 1,
                {k: v["r_div"] for k, v in rec.items()},
                (rec.get("pkg4log") or {}).get("first", {}).get("cover alert"),
                (rec.get("pkg4log") or {}).get("first", {}).get("relink alert"),
                (r.get("counted") or {}).get("react_from"), n.get("plain_vs_log_first_divergence"),
                (rec.get("pkg4on3log") or {}).get("r_div_vs_pkg3"), (rec.get("pkg3log") or {}).get("vs_old_tree"),
                (n.get("cpu") or {}).get("p99"), (n.get("cpu") or {}).get("max")), flush=True)


if __name__ == "__main__":
    main()
