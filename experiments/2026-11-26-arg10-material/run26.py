"""Local runs on the 35 server games of window v26 = PKG1 (docs/selection-argument-10.md 14, 16, 17). Folders from
experiments/2026-11-26-build-pkg1b/mkup.py (scratch arg10mat/up: pkg1 = the exact upload, pkg1log = + debug.log/report copy, nop1log = P5 only,
nop5log = P1 only). Per game (record puppet of the server game's opponent, the server seat and mapSeed, --tle 10):
  identity   pkg1 (the upload folder) vs the server game: first divergence (rerun once when not null, both recorded), result, rounds, CPU of our units;
             pkg1log vs the server game, and vs the pkg1 run (the log copy must not change what a unit does);
  r_div      nop1log and nop5log record runs: first round whose state (entities, team values, store; no mask) differs from the server game
             (rdiv10.raw_first_div);
  pairs      NOP1 (P1 off, arm pkg1log vs nop1log) and NOP5 (P5 off, arm pkg1log vs nop5log): FROM = min(r_div of the two) - 1 (None: neither leaves
             the server game); both play the react puppet from FROM (PUPPET_REACT_FROM), r_part = their first state difference.
Held-out games and the eight forbidden maps are refused before anything is decoded. Replays/stderr in scratch WORK26/<gid>/.
  python3 -I experiments/2026-11-26-arg10-material/run26.py [--jobs 4] [--only gid_prefix ...]   -> runs/<gid>.json
Failed commands print EXIT n."""
import argparse, json, multiprocessing as mp, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common26 as common  # noqa: E402  (chdir ROOT)
import branch, decode, rdiv10  # noqa: E402

UPSS = os.environ.get("UPSS") or common.UP26
WORK = common.WORK26


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))] if xs else None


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
    return {"turns": len(us), "p50": pct(us, 0.5), "p99": pct(us, 0.99), "max": max(us) if us else None, "tle": tle}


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


def one(g):
    res = {"gid": g["gid"], "team": g["team"], "map": g["map"], "seat": g["seat"], "seed": g["seed"], "version": g["version"]}
    assert g["map"] not in common.SEEN_FORBID
    if g["holdout"]:
        res["refused"] = "holdout"
        return res
    work = os.path.join(WORK, g["gid"])
    os.makedirs(work, exist_ok=True)
    sc = branch.build_script(g["path"], g["map"], g["team_id"])
    pr = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp"), mode="record")
    pq = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp_react"), mode="react")
    srv_rows = rows_of(g["path"])
    # --- identity: pkg1 (upload) vs the server game
    ident = []
    for attempt in (1, 2):
        nm = "id_pkg1" if attempt == 1 else "id_pkg1_rerun"
        loc = os.path.join(work, nm + ".replay26")
        for ext in (".done",):
            try:
                os.remove(loc[:-len(".replay26")] + ext)
            except OSError:
                pass
        loc = play(g, "pkg1", pr, work, nm)
        if loc is None:
            res["error"] = "pkg1 run failed"; return res
        f = branch.fidelity(g["path"], loc)
        ident.append({"attempt": attempt, "first_divergence": f["first_divergence"], "diff": (f["diff"] or [None])[0],
                      "result": [f["result_server"], f["result_local"]], "rounds": [f["rounds_server"], f["rounds_local"]], "cpu": cpu_ours(loc, g["seat"]),
                      "v3err": sum(1 for l in open(loc[:-len(".replay26")] + ".err") if l.startswith("V3ERR"))})
        if f["first_divergence"] is None:
            break
    res["identity_pkg1"] = ident
    loc_plain = loc
    # --- pkg1log vs the server game and vs pkg1
    locl = play(g, "pkg1log", pr, work, "rec_pkg1log")
    if locl is None:
        res["error"] = "pkg1log run failed"; return res
    f = branch.fidelity(g["path"], locl)
    f2 = branch.fidelity(loc_plain, locl)
    res["identity_pkg1log"] = {"first_divergence_vs_server": f["first_divergence"], "first_divergence_vs_pkg1": f2["first_divergence"],
                               "result_same": f["result_server"] == f["result_local"], "rounds": [f["rounds_server"], f["rounds_local"]]}
    # --- record runs of the counterfactual copies: r_div vs the server game
    rdiv, rec = {"pkg1log": rdiv10.raw_first_div(srv_rows, rows_of(locl))}, {"pkg1log": locl}
    for tag in ("nop1log", "nop5log"):
        loc = play(g, tag, pr, work, "rec_" + tag)
        if loc is None:
            res["error"] = "record run failed " + tag; return res
        rdiv[tag] = rdiv10.raw_first_div(srv_rows, rows_of(loc))
        rec[tag] = loc
    res["r_div"] = rdiv
    cache = {}

    def react(tag, frm):
        k = (tag, frm)
        if k not in cache:
            cache[k] = play(g, tag, pq, work, "react_%s_%d" % (tag, frm), {"PUPPET_REACT_FROM": str(frm)})
        return cache[k]
    res["pairs"] = {}
    for name, tb in (("nop1", "nop1log"), ("nop5", "nop5log")):
        ds = [d for d in (rdiv["pkg1log"], rdiv[tb]) if d is not None]
        pr_ = {"r_div_arm": rdiv["pkg1log"], "r_div_cf": rdiv[tb]}
        if not ds:
            pr_["r_part"] = None
            pr_["note"] = "neither arm leaves the server game"
        else:
            frm = min(ds) - 1
            la, lb = react("pkg1log", frm), react(tb, frm)
            if la is None or lb is None:
                res["error"] = "react run failed " + name; return res
            pr_["react_from"] = frm
            pr_["arm_react_replay"] = os.path.basename(la)
            pr_["cf_react_replay"] = os.path.basename(lb)
            ra, rb = rows_of(la), rows_of(lb)
            pr_["r_part"] = rdiv10.raw_first_div(ra, rb)
            pr_["arm_react_vs_server_first_div"] = rdiv10.raw_first_div(srv_rows, ra)
            f = branch.fidelity(la, lb)
            pr_["result"] = {"arm": f["result_server"], "cf": f["result_local"]}
            pr_["rounds"] = {"arm": f["rounds_server"], "cf": f["rounds_local"]}
        res["pairs"][name] = pr_
    os.makedirs(os.path.join(HERE, "runs"), exist_ok=True)
    json.dump(res, open(os.path.join(HERE, "runs", g["gid"] + ".json"), "w"), indent=1)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    assert a.jobs <= 4
    gs, _ = common.load26()
    assert all(os.path.isfile(g["path"]) for g in gs)
    if a.only:
        gs = [g for g in gs if any(g["gid"].startswith(o) for o in a.only)]
    print("$ python3 -I %s --jobs %d%s (%d games)" % (os.path.relpath(__file__, common.ROOT), a.jobs, " --only " + " ".join(a.only) if a.only else "", len(gs)), flush=True)
    with mp.Pool(a.jobs) as pool:
        for r in pool.imap_unordered(one, gs):
            ids = r.get("identity_pkg1") or [{}]
            il = r.get("identity_pkg1log") or {}
            ps = r.get("pairs") or {}
            print("%s %-12s %-8s seat %s: %s id_pkg1=%s%s id_log=%s/%s r_div=%s %s p99=%s max=%s tle=%s" % (
                r["gid"][:8] + r["gid"][-2:], r["team"][:12], r["map"], r["seat"], r.get("refused") or r.get("error") or "ok",
                ids[0].get("first_divergence"), (" rerun=%s" % ids[1].get("first_divergence")) if len(ids) > 1 else "",
                il.get("first_divergence_vs_server"), il.get("first_divergence_vs_pkg1"), r.get("r_div"),
                " ".join("%s:r_part=%s from=%s" % (k, v.get("r_part"), v.get("react_from")) for k, v in ps.items()),
                ids[-1].get("cpu", {}).get("p99"), ids[-1].get("cpu", {}).get("max"), ids[-1].get("cpu", {}).get("tle")), flush=True)


if __name__ == "__main__":
    main()
