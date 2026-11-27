"""Server-game reruns of the package-3 build (docs/build-pkg3-2026-11-27.md; docs/selection-argument-12.md 12.10 "같음" S1-S3,
smoke facts): the 35 argument-9 server games of the v20 holdn window (record puppet of the opponent, the server's seat and
mapSeed, --tle 10; held-out games and the forbidden maps refused before anything is decoded: common9.load9 asserts the map,
Holdout.why on both team ids; experiments/2026-11-26-build-pkg2/run2.py is the pattern). Folders from mkup.py (UPSS):
  off      (BASE26 + MARK = PKG3_BASE + MARK) record run: S1 (the same game as the server's: first divergence None, same
           result and rounds) and CPU off;
  baselog  (PKG3_BASE + MARK + LOG) record run: the log copy with the bundle off plays the server game too;
  c1log, c2log, c3log (one part alone + MARK + LOG) record runs: r_div = the first round whose state (entities, team values,
           the 16-slot store) differs from the server game (rdiv10.raw_first_div); S2 wants r_div None or >= the round of
           the part's first line (C1 `raid name`, C2 `pass spike`, C3 `lau known`); S3 (C3): no `lau known` -> r_div None;
  pkg3log  (PKG3 + MARK + LOG) record run (r_div, first lines), then the counted run: the react puppet from FROM = r_div - 1
           (PUPPET_REACT_FROM; rounds <= FROM replay the record); None: the record run is the counted run;
  pkg3     (the upload folder) the same run as the counted one: CPU on, and the log copy must play the same.
Writes runs/<gid>.json; replays and stderr in scratch WORK/<gid>/ (the counts read the .err files there).
  FLORENT_SCRATCH=<scratch>/florent UPSS=<folders> python3 -I experiments/2026-11-27-build-pkg3/run3.py [--jobs 2] [--only ...]
Failed commands print EXIT n."""
import argparse, json, multiprocessing as mp, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg9-material"))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-26-arg9b-material"))
import common9 as common  # noqa: E402  (chdir ROOT)
import branch, decode  # noqa: E402
import rdiv10  # noqa: E402

UPSS = os.environ.get("UPSS") or os.path.join(common.SCRATCH, "pkg3", "up")
WORK = os.path.join(common.SCRATCH, "pkg3", "srv")
RX = re.compile(r"^DL pkg3 (\S+(?: (?:wait|waitsum|roam|name|start|target|pause|spike|end|stop|closed|skip|enter|none|known|avoid|forced|refuse|stepoff|noexit|stand_drop))?) r(\d+) ")
FIRST = {"c1log": "raid name", "c2log": "pass spike", "c3log": "lau known"}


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


def ents_first_div(rows_a, rows_b):
    """The first round whose entities or team numbers differ (the store left out): argument 12 14.1's heartbeat flag
    (comms.HB_ROAM) changes the store before C1's first name, nothing a unit does."""
    for r in range(min(len(rows_a), len(rows_b))):
        x, y = rows_a[r], rows_b[r]
        if x["ents"] != y["ents"] or any(x[t][k] != y[t][k] for t in "AB" for k in branch.ROW_KEYS):
            return r
    return None


def firsts(err):
    """First round of every `DL pkg3` line kind (`turn` lines left out)."""
    out = {}
    for l in err.splitlines():
        m = RX.match(l)
        if m and m.group(1) != "turn" and m.group(1) not in out:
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
    n = {}
    for l in err.splitlines():
        if l.startswith("V3 "):
            try:
                d = json.loads(l[3:])
                n[(d["team"], d["id"])] = d.get("errors", 0)
            except ValueError:
                pass
    return sum(n.values())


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
    for tag in ("baselog", "c1log", "c2log", "c3log", "pkg3log"):
        loc, err = play(g, tag, pr, work, "rec_" + tag)
        if loc is None:
            res["error"] = "record run failed " + tag
            return res
        rows = branch.state_rows(loc)[0]
        rec[tag] = {"r_div": rdiv10.raw_first_div(srv, rows), "r_div_ents": ents_first_div(srv, rows), "first": firsts(err),
                    "v3err": v3err(err), "report_errors": report_errors(err), "rounds": len(rows)}
    res["rec"] = rec
    rd = rec["pkg3log"]["r_div"]
    if rd is None:
        res["counted"] = {"run": "rec_pkg3log", "react_from": None}
        loc, err = play(g, "pkg3", pr, work, "plain_rec")
        counted = os.path.join(work, "rec_pkg3log.replay26")
    else:
        frm = rd - 1
        env = {"PUPPET_REACT_FROM": str(frm)}
        la, ea = play(g, "pkg3log", pq, work, "react_pkg3log_%d" % frm, env)
        if la is None:
            res["error"] = "react run failed"
            return res
        res["counted"] = {"run": "react_pkg3log_%d" % frm, "react_from": frm, "first": firsts(ea), "v3err": v3err(ea),
                          "report_errors": report_errors(ea)}
        loc, err = play(g, "pkg3", pq, work, "plain_react_%d" % frm, env)
        counted = la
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
    print("$ FLORENT_SCRATCH=$F UPSS=$S/up python3 -I %s --jobs %d%s (%d games)" % (os.path.relpath(__file__, common.ROOT), a.jobs,
          " --only " + " ".join(a.only) if a.only else "", len(gs)), flush=True)
    with mp.Pool(a.jobs) as pool:
        for r in pool.imap_unordered(one, gs):
            o = r.get("off") or {}
            n = r.get("on") or {}
            rec = r.get("rec") or {}
            print("%s %-12s %-8s seat %s: %s off_div=%s off_res_same=%s r_div=%s first=%s counted=%s plain_vs_log=%s off_p99=%s on_p99=%s on_max=%s" % (
                r["gid"][:8] + r["gid"][-2:], r["team"][:12], r["map"], r["seat"], r.get("refused") or r.get("error") or "ok",
                o.get("first_divergence"), (o.get("result") or [0, 1])[0] == (o.get("result") or [0, 1])[1] and len(set(o.get("rounds") or [0, 1])) == 1,
                {k: v["r_div"] for k, v in rec.items()},
                {k: rec[k]["first"].get(FIRST[k]) for k in FIRST if k in rec},
                (r.get("counted") or {}).get("react_from"), n.get("plain_vs_log_first_divergence"),
                (o.get("cpu") or {}).get("p99"), (n.get("cpu") or {}).get("p99"), (n.get("cpu") or {}).get("max")), flush=True)


if __name__ == "__main__":
    main()
