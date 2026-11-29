"""Local runs on the server games of argument 13 (docs/selection-argument-13.md 7.0, 7.3, 7.5, 12.1, 12.10 10-12, 14.3). Folders from mkup.py of
the PKG4 build (scratch arg13mat/up, code 4412e24; pkg4 = the exact upload 643c39ad7441aeeb, off = BASE26 + MARK = what v20 ran). Per game
(record puppet of the server game's opponent, the server seat and mapSeed, --tle 10; held-out games and the eight forbidden maps are refused
before anything is decoded):
  set v29 (70 server games of PKG4):
    identity   pkg4 (upload folder) vs the server game: first divergence (rerun once when not null, both recorded), result, rounds, CPU;
               pkg4log (+ debug.log copy) vs the server game and vs the pkg4 run;
    r_div      nok1log (K1 off = BASE26 + K2) and nok2log (K2 off = BASE26 + K1) record runs: first round whose state (entities, team values,
               store; rdiv10.raw_first_div) differs from the server game;
    pairs      K2 (arm pkg4log vs nok2log) and K1 harm (arm pkg4log vs nok1log): FROM = min(r_div of the two) - 1 (None: neither leaves the
               server game); both play the react puppet from FROM (PUPPET_REACT_FROM).
  set fresh (56 v20 server games of 14.4):
    identity   off (BASE26 + MARK = v20's play) vs the server game (inclusion condition: first divergence None, result, rounds), rerun when
               not null; baselog (BASE26 + MARK + LOG) vs the server game;
    giyeok     (ㄱ) frame: k1b26log (BASE26 + K1 + LOG, = PKG4_K1B26) and baselog; record runs, then both on the react puppet from
               FROM = min(r_div) - 1 (the base is the server game: r_div None).
Replays/stderr in scratch WORK13/<set>/<gid>/.
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg13-material/run13.py --set v29|fresh [--jobs 4] [--only gid_prefix ...] -> runs_<set>/<gid>.json
Failed commands print EXIT n."""
import argparse, json, multiprocessing as mp, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common13 as common  # noqa: E402  (chdir ROOT)
import branch, decode, rdiv10  # noqa: E402

UPSS = os.environ.get("UPSS") or common.UP13
WORK = common.WORK13
SET = "v29"


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))] if xs else None


def cpu_ours(path, seat):
    d = decode.decode(path, True)
    team = {lf["id"]: lf["team"] for lf in d["lifetimes"]}
    us, core_us, tle = [], [], 0
    cid = next((lf["id"] for lf in d["lifetimes"] if lf["team"] == seat and lf.get("kind") == "core"), None)
    for turn in decode.read_replay(path).get("turns", []):
        for u in turn.get("updates", []):
            bo = u.get("bot_output")
            if bo is not None and team.get(bo.get("id", 0)) == seat:
                us.append(bo.get("exec_time_us", 0))
                tle += 1 if bo.get("tled") else 0
                if bo.get("id") == cid:
                    core_us.append(bo.get("exec_time_us", 0))
    return {"turns": len(us), "p50": pct(us, 0.5), "p99": pct(us, 0.99), "max": max(us) if us else None, "tle": tle,
            "core_p99": pct(core_us, 0.99), "core_max": max(core_us) if core_us else None}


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


def play(g, tag, opp, work, name, env=None):
    loc = os.path.join(work, name + ".replay26")
    done = loc[:-len(".replay26")] + ".done"
    if os.path.isfile(loc) and os.path.getsize(loc) > 0 and os.path.isfile(done):
        return loc
    p = run(g, tag, opp, loc, env)
    if p.returncode:
        return None
    open(done, "w").write("1")
    return loc


def rows_of(path):
    return branch.state_rows(path)[0]


def v3err(loc):
    return sum(1 for l in open(loc[:-len(".replay26")] + ".err", errors="replace") if l.startswith("V3ERR"))


def ident(g, tag, pr, work, label, res_key):
    out = []
    loc = None
    for attempt in (1, 2):
        nm = "id_%s" % label if attempt == 1 else "id_%s_rerun" % label
        loc = os.path.join(work, nm + ".replay26")
        try:
            os.remove(loc[:-len(".replay26")] + ".done")
        except OSError:
            pass
        loc = play(g, tag, pr, work, nm)
        if loc is None:
            return None, out
        f = branch.fidelity(g["path"], loc)
        out.append({"attempt": attempt, "first_divergence": f["first_divergence"], "diff": (f["diff"] or [None])[0],
                    "result": [f["result_server"], f["result_local"]], "rounds": [f["rounds_server"], f["rounds_local"]],
                    "cpu": cpu_ours(loc, g["seat"]), "v3err": v3err(loc)})
        if f["first_divergence"] is None:
            break
    return loc, out


def one(g):
    res = {"gid": g["gid"], "team": g["team"], "map": g["map"], "seat": g["seat"], "seed": g["seed"], "version": g["version"]}
    assert g["map"] not in common.SEEN_FORBID
    if g["holdout"]:
        res["refused"] = "holdout"
        return res
    work = os.path.join(WORK, SET, g["gid"])
    os.makedirs(work, exist_ok=True)
    sc = branch.build_script(g["path"], g["map"], g["team_id"])
    pr = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp"), mode="record")
    pq = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp_react"), mode="react")
    srv_rows = rows_of(g["path"])
    cache = {}

    def react(tag, frm):
        k = (tag, frm)
        if k not in cache:
            cache[k] = play(g, tag, pq, work, "react_%s_%d" % (tag, frm), {"PUPPET_REACT_FROM": str(frm)})
        return cache[k]

    def pair(tag_a, tag_b, rd, locs):
        ds = [d for d in (rd[tag_a], rd[tag_b]) if d is not None]
        pr_ = {"arm": tag_a, "cf": tag_b, "r_div_arm": rd[tag_a], "r_div_cf": rd[tag_b]}
        if not ds:
            pr_["r_part"] = None
            pr_["note"] = "neither arm leaves the server game"
            return pr_
        frm = min(ds) - 1
        la, lb = react(tag_a, frm), react(tag_b, frm)
        if la is None or lb is None:
            return {"error": "react run failed"}
        pr_["react_from"] = frm
        pr_["arm_react"] = "react_%s_%d" % (tag_a, frm)
        pr_["cf_react"] = "react_%s_%d" % (tag_b, frm)
        ra, rb = rows_of(la), rows_of(lb)
        pr_["r_part"] = rdiv10.raw_first_div(ra, rb)
        pr_["arm_react_vs_server_first_div"] = rdiv10.raw_first_div(srv_rows, ra)
        f = branch.fidelity(la, lb)
        pr_["result"] = {"arm": f["result_server"], "cf": f["result_local"]}
        pr_["rounds"] = {"arm": f["rounds_server"], "cf": f["rounds_local"]}
        return pr_

    if SET == "v29":
        loc_plain, ids = ident(g, "pkg4", pr, work, "pkg4", "identity_pkg4")
        if loc_plain is None:
            res["error"] = "pkg4 run failed"; return res
        res["identity_pkg4"] = ids
        locl = play(g, "pkg4log", pr, work, "rec_pkg4log")
        if locl is None:
            res["error"] = "pkg4log run failed"; return res
        f = branch.fidelity(g["path"], locl)
        f2 = branch.fidelity(loc_plain, locl)
        res["identity_pkg4log"] = {"first_divergence_vs_server": f["first_divergence"], "first_divergence_vs_pkg4": f2["first_divergence"],
                                   "result_same": f["result_server"] == f["result_local"], "rounds": [f["rounds_server"], f["rounds_local"]],
                                   "v3err": v3err(locl)}
        first_run = os.path.join(work, "rec_pkg4log_first.replay26")     # a first run that diverged was set aside by hand and the log copy rerun (rerun_log13.py)
        if os.path.isfile(first_run):
            res["identity_pkg4log"]["first_run_divergence_vs_server"] = branch.fidelity(g["path"], first_run)["first_divergence"]
            res["identity_pkg4log"]["note"] = "first run diverged (log copy, nondeterministic under load); replaced by an identical rerun (rerun_log13_log.txt)"
        rdiv, locs = {"pkg4log": rdiv10.raw_first_div(srv_rows, rows_of(locl))}, {"pkg4log": locl}
        for tag in ("nok1log", "nok2log"):
            loc = play(g, tag, pr, work, "rec_" + tag)
            if loc is None:
                res["error"] = "record run failed " + tag; return res
            rdiv[tag] = rdiv10.raw_first_div(srv_rows, rows_of(loc))
            locs[tag] = loc
        res["r_div"] = rdiv
        res["pairs"] = {"K2": pair("pkg4log", "nok2log", rdiv, locs), "K1harm": pair("pkg4log", "nok1log", rdiv, locs)}
        for k, v in res["pairs"].items():
            if "error" in v:
                res["error"] = k + " " + v["error"]; return res
    else:
        loc_plain, ids = ident(g, "off", pr, work, "off", "identity_off")
        if loc_plain is None:
            res["error"] = "off run failed"; return res
        res["identity_off"] = ids
        rdiv, locs = {}, {}
        for tag in ("baselog", "k1b26log"):
            loc = play(g, tag, pr, work, "rec_" + tag)
            if loc is None:
                res["error"] = "record run failed " + tag; return res
            rdiv[tag] = rdiv10.raw_first_div(srv_rows, rows_of(loc))
            locs[tag] = loc
        res["r_div"] = rdiv
        res["identity_baselog"] = {"first_divergence_vs_server": branch.fidelity(g["path"], locs["baselog"])["first_divergence"]}
        res["pairs"] = {"giyeok": pair("k1b26log", "baselog", rdiv, locs)}
        if "error" in res["pairs"]["giyeok"]:
            res["error"] = "giyeok " + res["pairs"]["giyeok"]["error"]; return res
    os.makedirs(os.path.join(HERE, "runs_" + SET), exist_ok=True)
    json.dump(res, open(os.path.join(HERE, "runs_" + SET, g["gid"] + ".json"), "w"), indent=1)
    return res


def main():
    global SET
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True, choices=("v29", "fresh"))
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    assert a.jobs <= 4
    SET = a.set
    gs, _ = common.load13(SET)
    assert all(os.path.isfile(g["path"]) for g in gs)
    if a.only:
        gs = [g for g in gs if any(g["gid"].startswith(o) for o in a.only)]
    print("$ python3 -I %s --set %s --jobs %d%s (%d games)" % (os.path.relpath(__file__, common.ROOT), SET, a.jobs, " --only " + " ".join(a.only) if a.only else "", len(gs)), flush=True)
    with mp.Pool(a.jobs, initializer=_init, initargs=(SET,)) as pool:
        for r in pool.imap_unordered(one, gs):
            ids = r.get("identity_pkg4") or r.get("identity_off") or [{}]
            ps = r.get("pairs") or {}
            print("%s %-12s %-8s seat %s: %s id=%s%s r_div=%s %s p99=%s max=%s tle=%s" % (
                r["gid"][:8] + r["gid"][-2:], r["team"][:12], r["map"], r["seat"], r.get("refused") or r.get("error") or "ok",
                ids[0].get("first_divergence"), (" rerun=%s" % ids[1].get("first_divergence")) if len(ids) > 1 else "", r.get("r_div"),
                " ".join("%s:r_part=%s from=%s" % (k, v.get("r_part"), v.get("react_from")) for k, v in ps.items()),
                ids[-1].get("cpu", {}).get("p99"), ids[-1].get("cpu", {}).get("max"), ids[-1].get("cpu", {}).get("tle")), flush=True)


def _init(s):
    global SET
    SET = s


if __name__ == "__main__":
    main()
