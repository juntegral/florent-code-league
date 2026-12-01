"""Item 6 (ㄱ): C3 on base records (docs/selection-argument-12.md 7.2 C3 (ㄱ), 7.4, 12.3, 12.5, 12.7): the games of the base (v20 holdn window 35 games, and the v20 games of the
count sample P whose replays are in the other scratch) in which our builder was thrown onto a mine. Arm = base26 + C3 (folder c3log), reference = base26 (folder baselog), both +
MARK + LOG, record puppet of the base game's opponent, the base game's seat and mapSeed, --tle 10; identity: the reference must be the base game (no first divergence), games
where it is not are dropped and listed. Scene = the first thrown mine death of our builder in the base game (round r_t, builder u). FROM = (first round the arm's record run differs
from the base game) - 1; both play the react puppet from FROM (none: the arm is the base game, nothing to react to). hit: in the arm u is not thrown in [r_t-1, r_t] and alive at
min(r_t + 20, last round); indistinct: the reference (react) too; F1: the reference's react run equals the base game in [r_t-2, r_t] (branch.fidelity first divergence None or > r_t);
F2: PUPPET_FAIL/REPATH/RETRY lines of opponent units within Chebyshev 2 of u's tile (reference, round r_t-1) in [r_t-2, r_t] of the arm run, `launch`-action lines apart.
harm (12.7): r300 (or game end) connected Ti of ours arm vs reference, first difference a C3 action, deaths of our builders in [r_part, r300] equal; stand_drop and defend nostand/built
counted side by side. Held-out games and forbidden maps refused before decoding. At most 4 game processes.
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg12-material/c3a28.py select|run|analyze"""
import collections, json, multiprocessing as mp, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib28 as L  # noqa: E402
ROOT = L.common.ROOT
for p in ("2026-11-26-arg11-count", "2026-11-27-build-pkg3"):
    sys.path.insert(0, os.path.join(ROOT, "experiments", p))
import graphfeat as G  # noqa: E402
import spike_count as SC  # noqa: E402
import branch, decode, rdiv10  # noqa: E402
import run28  # noqa: E402

SC.RMAX = 1000
cheb = SC.cheb
WORK = os.path.join(L.common.SCRATCH, "arg12mat", "c3a")
SEL = os.path.join(HERE, "c3a_sel.json")
C3LINES = ("lau known", "lau avoid", "lau stepoff", "lau stand_drop", "lau forced", "lau refuse", "lau noexit")


def candidates():
    ops = L.common.challenge.Ops()
    H = L.common.holdout.Holdout()
    rows, seen = [], set()
    for src in (os.path.join(ROOT, "experiments", "2026-11-27-arg12-review", "games_windows.json"), os.path.join(ROOT, "experiments", "2026-11-27-arg12-count", "games.json")):
        for s in json.load(open(src)):
            if s["version"] != 20 or s["map"] == "oresund":
                continue
            gid = "%s_game_%s" % (s["match_id"], s["game"])
            if gid in seen:
                continue
            seen.add(gid)
            assert s["map"] not in L.common.SEEN_FORBID
            why = H.why(s["match_id"], s["map"], s["opp_id"]) or H.why(s["match_id"], s["map"], L.common.OUR_ID)
            if why:
                rows.append({"gid": gid, "refused": "holdout"})
                continue
            info = json.load(open(ops.info_path(s["match_id"])))
            seed = [g["mapSeed"] for g in info["games"] if g["gameNumber"] == s["game"]][0]
            rows.append({"gid": gid, "path": s["path"], "map": s["map"], "seat": s["seat"], "team": s["opp_name"], "team_id": s["opp_id"], "seed": seed, "opp_side": "B" if s["seat"] == "A" else "A",
                         "match_id": s["match_id"], "game": s["game"], "src": os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(s["path"])))) if False else ("window" if "games_windows" in src else "P")})
    return rows


def thrown_deaths(path, S):
    g = SC.Game(path)
    out = []
    for e in g.ev:
        if e[1] != "mine":
            continue
        r, vid, mp_ = e[0], e[3], (e[4], e[5])
        v = g.byid.get(vid)
        if not v or v["team"] != S or v["kind"] != "builder_bot":
            continue
        prev = g.bpos[vid].get(r - 1)
        if prev is not None and abs(prev[0] - mp_[0]) + abs(prev[1] - mp_[1]) > 1:
            out.append((r, vid))
    return sorted(out)


def sel_one(c):
    if c.get("refused"):
        return c
    G.refuse_holdout(c["path"], c["map"], c["team_id"])
    G.refuse_holdout(c["path"], c["map"], L.common.OUR_ID)
    c = dict(c)
    c["thrown"] = thrown_deaths(c["path"], c["seat"])
    return c


def select():
    cs = candidates()
    with mp.Pool(3) as p:
        cs = p.map(sel_one, cs)
    json.dump(cs, open(SEL, "w"), indent=1)
    sel = [c for c in cs if c.get("thrown")]
    print("candidates %d (holdout-refused %d); games with a thrown mine death of our builder: %d; by opponent: %s; by source: %s" % (
        len(cs), sum(1 for c in cs if c.get("refused")), len(sel), dict(collections.Counter(c["team"] for c in sel)), dict(collections.Counter(c["src"] for c in sel))))


def one(c):
    gid = c["gid"]
    w = os.path.join(WORK, gid)
    os.makedirs(w, exist_ok=True)
    G.refuse_holdout(c["path"], c["map"], c["team_id"])
    G.refuse_holdout(c["path"], c["map"], L.common.OUR_ID)
    sc = branch.build_script(c["path"], c["map"], c["team_id"])
    pr = branch.write_puppet(sc, c["opp_side"], os.path.join(w, "opp"), mode="record")
    pq = branch.write_puppet(sc, c["opp_side"], os.path.join(w, "opp_react"), mode="react")
    srv = branch.state_rows(c["path"])[0]
    res = {"gid": gid, "team": c["team"], "map": c["map"], "src": c["src"], "thrown": c["thrown"]}
    rd = {}
    rec = {}
    for tag in ("baselog", "c3log"):
        loc = run28.play(c, tag, pr, w, "rec_" + tag)
        if loc is None:
            res["error"] = "record " + tag
            return res
        rec[tag] = loc
        rd[tag] = rdiv10.raw_first_div(srv, branch.state_rows(loc)[0])
    res["r_div"] = rd
    if rd["baselog"] is not None:
        res["dropped"] = "reference (base26 + LOG) differs from the base game at round %s" % rd["baselog"]
    if rd["c3log"] is None:
        res["note"] = "the arm's record run equals the base game (C3 changed nothing)"
        ra, rf = rec["c3log"], rec["baselog"]
    else:
        frm = min(d for d in rd.values() if d is not None) - 1
        res["react_from"] = frm
        ra = run28.play(c, "c3log", pq, w, "react_c3log_%d" % frm, {"PUPPET_REACT_FROM": str(frm)})
        rf = run28.play(c, "baselog", pq, w, "react_baselog_%d" % frm, {"PUPPET_REACT_FROM": str(frm)})
        if ra is None or rf is None:
            res["error"] = "react run"
            return res
        res["arm_react"], res["ref_react"] = os.path.basename(ra), os.path.basename(rf)
    res["arm"], res["ref"] = os.path.basename(ra), os.path.basename(rf)
    return res


def run():
    sel = [c for c in json.load(open(SEL)) if c.get("thrown")]
    print("$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-arg12-material/c3a28.py run (%d games)" % len(sel), flush=True)
    out = []
    with mp.Pool(4) as p:
        for r in p.imap_unordered(one, sel):
            print(r["gid"][:8] + r["gid"][-2:], r["team"][:10], r["map"], r.get("src"), r.get("error") or "ok", "r_div=%s from=%s %s" % (r.get("r_div"), r.get("react_from"), r.get("dropped") or r.get("note") or ""), flush=True)
            out.append(r)
    json.dump(out, open(os.path.join(HERE, "c3a_runs.json"), "w"), indent=1)


def thrown_at(g, u, q):
    pos = g.bpos.get(u, {})
    a, b = pos.get(q - 1), pos.get(q)
    return a is not None and b is not None and abs(a[0] - b[0]) + abs(a[1] - b[1]) > 1


def fate(g, u, r_t, S):
    """u's fate in a replay: thrown in [r_t-1, r_t], died (round, cause), alive at min(r_t + 20, R)."""
    l = g.byid.get(u)
    if l is None:
        return {"exists": False}
    q = min(r_t + 20, g.R)
    th = [qq for qq in (r_t - 1, r_t) if thrown_at(g, u, qq)]
    f = {"exists": True, "thrown": th, "alive_end": g.alive(l, q), "check_round": q, "died": l["died"]}
    mr = g.mine_v.get(u)
    f["mine_death_in_scene"] = bool(l["died"] is not None and mr is not None and r_t - 1 <= mr <= r_t + 1)   # a thrown builder dies on the mine (no position that round)
    if l["died"] is not None:
        f["cause"] = g.cause(l["died"], u, S, l["x"], l["y"]) if False else ("mine" if g.mine_v.get(u) is not None and l["died"] - 1 <= g.mine_v[u] <= l["died"] else "other")
    return f


def ti_conn(g, S, r):
    fg = G.flow_graph(g.state(r), S)
    reach = G._reach_core(fg)
    return len([p for p, k in fg["nodes"].items() if k == "harvester" and p in reach and g.env(p) == G.ORE_TI])


def ana_one(r):
    if r.get("error") or r.get("dropped"):
        return r
    c = [x for x in json.load(open(SEL)) if x["gid"] == r["gid"]][0]
    G.refuse_holdout(c["path"], c["map"], c["team_id"])
    G.refuse_holdout(c["path"], c["map"], L.common.OUR_ID)
    w = os.path.join(WORK, r["gid"])
    S, E = c["seat"], c["opp_side"]
    r_t, u = c["thrown"][0]
    arm_p, ref_p = os.path.join(w, r["arm"]), os.path.join(w, r["ref"])
    ga, gr = SC.Game(arm_p), SC.Game(ref_p)
    out = dict(r, scene=[r_t, u], n_thrown=len(c["thrown"]))
    out["arm_fate"], out["ref_fate"] = fate(ga, u, r_t, S), fate(gr, u, r_t, S)
    a, rf = out["arm_fate"], out["ref_fate"]
    out["hit"] = bool(a.get("exists") and not a["thrown"] and not a["mine_death_in_scene"] and a["alive_end"])
    out["indistinct"] = bool(out["hit"] and rf.get("exists") and not rf["thrown"] and not rf["mine_death_in_scene"] and rf["alive_end"])
    # fidelity
    f1 = branch.fidelity(c["path"], ref_p)
    out["f1"] = {"first_divergence": f1["first_divergence"], "ok": f1["first_divergence"] is None or f1["first_divergence"] > r_t}
    out["f2"] = None
    if r.get("react_from") is not None:
        pos = gr.bpos.get(u, {}).get(r_t - 1)
        arm_rows = branch.state_rows(arm_p)[0]
        ov = decode.overlays(arm_p)
        cnt, ex = [], []
        for rr, uid, text in ov["stdout"]:
            for ln in text.splitlines():
                m = re.match(r"^(PUPPET_FAIL|PUPPET_REPATH|PUPPET_RETRY) r(\d+) id(\d+) ?(.*)$", ln.strip())
                if not m or not (r_t - 2 <= int(m.group(2)) <= r_t):
                    continue
                i, q = int(m.group(3)), int(m.group(2))
                near = False
                for qq in (q, q - 1):
                    s = arm_rows[qq]["ents"].get(i) if 0 <= qq < len(arm_rows) else None
                    if s is not None and s[4] == E and pos is not None and cheb(eval(s[1]), pos) <= 2:
                        near = True
                if not near:
                    continue
                (ex if "launch" in m.group(4) else cnt).append(ln.strip()[:120])
        out["f2"] = {"ok": not cnt, "counted": cnt[:5], "n_counted": len(cnt), "n_launch_exempt": len(ex)}
    # harm
    R = min(300, ga.R, gr.R)
    ta, tr = ti_conn(ga, S, R), ti_conn(gr, S, R)
    rp = None
    if r.get("react_from") is not None:
        rp = rdiv10.raw_first_div(branch.state_rows(arm_p)[0], branch.state_rows(ref_p)[0])
    ls = L.dl(arm_p[:-9] + ".err")
    c3first = [(k, rr) for k, rr, who, uu, xy, kv, rest in ls if k in C3LINES and rp is not None and rp - 1 <= rr <= rp]
    da = sum(1 for l in ga.life if l["team"] == S and l["kind"] == "builder_bot" and l["died"] is not None and (rp or 0) <= l["died"] <= R)
    dr = sum(1 for l in gr.life if l["team"] == S and l["kind"] == "builder_bot" and l["died"] is not None and (rp or 0) <= l["died"] <= R)
    errs = {"arm": arm_p[:-9] + ".err", "ref": ref_p[:-9] + ".err"}

    def cnts(path):
        c_ = collections.Counter()
        for l in open(path, errors="replace"):
            if l.startswith("V3LOG") and " defend " in l:
                c_["defend_lines"] += 1
                c_["nostand"] += "nostand" in l
                c_["built"] += " built" in l
            if l.startswith("DL pkg3 lau stand_drop"):
                c_["stand_drop"] += 1
        return dict(c_)
    out["harm"] = {"r": R, "arm_ti": ta, "ref_ti": tr, "less": ta < tr, "r_part": rp, "first_div_c3": bool(c3first), "c3_lines_at_part": c3first[:3], "deaths_arm": da, "deaths_ref": dr,
                   "harm": bool(ta < tr and c3first and da == dr), "arm_counts": cnts(errs["arm"]), "ref_counts": cnts(errs["ref"])}
    out["arm_c3_lines"] = dict(collections.Counter(k for k, rr, who, uu, xy, kv, rest in ls if k in C3LINES))
    out["arm_c3_lines_u"] = [(k, rr, kv.get("br"), kv.get("l")) for k, rr, who, uu, xy, kv, rest in ls if k in C3LINES and uu == u and r_t - 30 <= rr <= r_t + 2][:8]
    return out


def summary(res):
    rows = []
    for lab, teams in (("EMPEROR Tung", ("EMPEROR Tung",)), ("Erebus", ("Erebus",)), ("Pantheon", ("Pantheon",)), ("all", ("EMPEROR Tung", "Erebus", "Pantheon"))):
        sel = [x for x in res if x["team"] in teams]
        ok = [x for x in sel if not x.get("dropped") and not x.get("error")]
        dropped = [x for x in sel if x.get("dropped")]
        fid_ok = [x for x in ok if x["f1"]["ok"] and (x["f2"] is None or x["f2"]["ok"])]
        hit = [x for x in fid_ok if x["hit"] and not x["indistinct"]]
        ind = [x for x in fid_ok if x["indistinct"]]
        miss = [x for x in fid_ok if not x["hit"]]
        hm = [x for x in ok if x["harm"]["harm"]]
        less = [x for x in ok if x["harm"]["less"]]
        rows.append((lab, len(sel), len(dropped), len(ok), len(fid_ok), len(ok) - len(fid_ok), len(hit), len(ind), len(miss), len(less), len(hm)))
    return L.table(("opponent", "base games with a throw", "dropped (reference != base game)", "scenes", "fidelity ok", "fidelity out", "hit", "indistinct", "miss", "harm: arm Ti < reference", "harm cells"), rows)


def analyze():
    runs = json.load(open(os.path.join(HERE, "c3a_runs.json")))
    print("$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-arg12-material/c3a28.py analyze (%d games)" % len(runs))
    with mp.Pool(3) as p:
        res = p.map(ana_one, runs)
    json.dump(res, open(os.path.join(HERE, "c3a28.json"), "w"), indent=1, default=list)
    print(summary(res))
    open(os.path.join(HERE, "c3a28.md"), "w").write(summary(res))
    for x in res:
        if x.get("dropped") or x.get("error"):
            print(x["gid"][:8] + x["gid"][-2:], x["team"][:10], x["map"], "DROPPED/ERR", x.get("dropped") or x.get("error"))
            continue
        print(x["gid"][:8] + x["gid"][-2:], x["team"][:10], x["map"], x["src"], "scene", x["scene"], "hit=%s indist=%s f1=%s f2=%s" % (x["hit"], x["indistinct"], x["f1"]["ok"], (x["f2"] or {}).get("ok")),
              "arm=%s ref=%s" % (x["arm_fate"], x["ref_fate"]), "harm=%s" % x["harm"]["harm"])


if __name__ == "__main__":
    {"select": select, "run": run, "analyze": analyze}[sys.argv[1]]()
