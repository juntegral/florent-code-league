"""(ㄱ) tool of argument 11 13.3 / 14 on the 35 v20 holdn server games (argument 9): arm = PKG2_NOM2 (base26 + P5 + M1, folder nom2log), base = PKG2_BASE
(base26 + P5, folder baselog), both before the same puppet: the record puppet of the server game's opponent from round 0, both switched to the
react puppet from FROM = min(r_div of the two arms) - 1 (r_div = first round whose state differs from the server game, rdiv10.raw_first_div; FROM None:
neither arm left the server game, the record runs are the pair). Pattern: experiments/2026-11-26-build-pkg2/run2.py pair "g" (same code path).
Folders from mkup27.py (scratch arg11mat/up). Held-out games and the forbidden maps are refused before anything is decoded.
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg11-material/run2g.py [--jobs 4] [--only gid_prefix ...]  -> runs_g/<gid>.json
Failed commands print EXIT n."""
import argparse, json, multiprocessing as mp, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common27 as common  # noqa: E402  (chdir ROOT)
import branch, decode  # noqa: E402
import rdiv10  # noqa: E402

UPSS = os.environ.get("UPSS") or common.UP27
WORK = os.path.join(common.WORK27, "g")
RX = re.compile(r"^DL pkg2 (\S+(?: (?:start|head|job|mine|pause|end|open|skip))?) r(\d+) ")
ACTS = ("ring mine", "ring job", "mine_yield", "rekill open")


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


def one(g):
    res = {"gid": g["gid"], "team": g["team"], "map": g["map"], "seat": g["seat"], "seed": g["seed"]}
    assert g["map"] not in common.SEEN_FORBID
    if g["holdout"]:
        res["refused"] = "holdout"
        return res
    work = os.path.join(WORK, g["gid"])
    os.makedirs(work, exist_ok=True)
    sc = branch.build_script(g["path"], g["map"], g["team_id"])
    pr = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp"), mode="record")
    pq = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp_react"), mode="react")
    srv = branch.state_rows(g["path"])[0]
    rdiv = {}
    for tag in ("nom2log", "baselog"):
        loc, err = play(g, tag, pr, work, "rec_" + tag)
        if loc is None:
            res["error"] = "record run failed " + tag
            return res
        rdiv[tag] = rdiv10.raw_first_div(srv, branch.state_rows(loc)[0])
    res["r_div"] = rdiv
    ds = [d for d in rdiv.values() if d is not None]
    pp = {"arm": "nom2log", "ref": "baselog", "r_div_arm": rdiv["nom2log"], "r_div_ref": rdiv["baselog"]}
    if not ds:
        pp.update(react_from=None, r_part=None, arm_run="rec_nom2log", ref_run="rec_baselog")
    else:
        frm = min(ds) - 1
        env = {"PUPPET_REACT_FROM": str(frm)}
        la, ea = play(g, "nom2log", pq, work, "react_nom2log_%d" % frm, env)
        lb, eb = play(g, "baselog", pq, work, "react_baselog_%d" % frm, env)
        if la is None or lb is None:
            res["error"] = "react run failed"
            return res
        pp.update(react_from=frm, arm_run="react_nom2log_%d" % frm, ref_run="react_baselog_%d" % frm,
                  r_part=rdiv10.raw_first_div(branch.state_rows(la)[0], branch.state_rows(lb)[0]))
    res["pair"] = pp
    os.makedirs(os.path.join(HERE, "runs_g"), exist_ok=True)
    json.dump(res, open(os.path.join(HERE, "runs_g", g["gid"] + ".json"), "w"), indent=1)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    assert a.jobs <= 4
    gs, _ = common.c9.load9()
    gs = [g for g in gs if g["arm"] == "holdn" and os.path.isfile(g["path"])]
    if a.only:
        gs = [g for g in gs if any(g["gid"].startswith(o) for o in a.only)]
    print("$ python3 -I experiments/2026-11-27-arg11-material/run2g.py --jobs %d%s (%d games)" % (a.jobs, " --only " + " ".join(a.only) if a.only else "", len(gs)), flush=True)
    with mp.Pool(a.jobs) as pool:
        for r in pool.imap_unordered(one, gs):
            p = r.get("pair") or {}
            print("%s %-12s %-8s seat %s: %s r_div=%s from=%s r_part=%s" % (r["gid"][:8] + r["gid"][-2:], r["team"][:12], r["map"], r["seat"],
                  r.get("refused") or r.get("error") or "ok", r.get("r_div"), p.get("react_from"), p.get("r_part")), flush=True)


if __name__ == "__main__":
    main()
