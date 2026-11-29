"""pre13: the (ㄱ) frame of argument 13 (docs/selection-argument-13.md 7.2 (ㄱ), 12.1, 12.6, 12.7, 14.3, 14.4) on the FRESH scoring sample (the eight
v20 dissect tickets of 14.4, 56 server games, the K1 counts on the 48 non-oresund ones) from the runs of run13.py --set fresh (arm PKG4_K1B26 + LOG =
k1b26log, base BASE26 + LOG = baselog, both on the record puppet and from FROM = the earlier divergence - 1 on the react puppet). Adapted from
experiments/2026-11-27-build-pkg4/pre4.py (the definitions of the truth, the dividing spike, hit / undist / miss branches are unchanged; its docstring
holds them); no verdict: the counts per opponent and the classes as the argument wrote them. Also the K1 cost rule (FIRST, r300: gain 2.5 x sum over
the dividing spike's harvesters (arm conn rounds - base conn rounds) in [r_p, 300]; cost = the arm's K1 mines <= r300: engine price + 0.01 x base price
of our builds after the mine up to r300) per hit game, and the harm facts of this frame (r150 connected Ti harvesters, arm vs base).
  FLORENT_SCRATCH=<scratch>/florent python3 -I experiments/2026-11-27-arg13-material/pre13.py  -> pre13_log.txt (stdout), pre13_rows.json"""
import json, os, re, sys
from collections import Counter, defaultdict
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib13 as L  # noqa: E402
common, C, G, cutlib, decode, cheb = L.common, L.C, L.G, L.cutlib, L.decode, L.cheb
c9 = L.common.c9
WORK = os.path.join(L.WORK, "fresh")
HMAX = L.HMAX
OPP = common.OPP
short = common.short
dl_lines = L.dl_lines
truth = L.truth


def analyze(job):
    g, j = job
    S = g["seat"]
    gid = g["gid"]
    w = os.path.join(WORK, gid)
    gy = j["pairs"]["giyeok"]
    if gy.get("react_from") is None:
        gy = {"arm": "rec_k1b26log", "base": "rec_baselog", "react_from": None}
    else:
        gy = {"arm": gy["arm_react"], "base": gy["cf_react"], "react_from": gy["react_from"]}
    arm_p = os.path.join(w, gy["arm"] + ".replay26")
    base_p = os.path.join(w, gy["base"] + ".replay26")
    arm_err = os.path.join(w, gy["arm"] + ".err")
    res = {"gid": gid, "opp": short(g["team"]), "map": g["map"], "seat": S, "react_from": gy["react_from"]}
    actx, aper = truth(arm_p, S)
    bctx, bper = truth(base_p, S)
    dls = dl_lines(arm_err)
    res["conn150"] = [len(aper.get(150, {}).get("conn", ())), len(bper.get(150, {}).get("conn", ()))]
    res["first_cover_line"] = min([d["r"] for d in dls if d["k"] == "cover"], default=None)
    # (라) precision and recall of the arm's alerts
    alerts = [d for d in dls if d["k"] == "cover" and d["s"] == "alert" and d["u"] == "c"]
    prec = []
    for d in alerts:
        r = d["r"]
        if r > HMAX - 1:
            continue
        ok = any(d["xy"] in aper.get(rr, {}).get("cov", ()) for rr in (r - 1, r))
        ok8 = any(d["xy"] in aper.get(rr, {}).get("cov", ()) for rr in range(r - 8, r + 1))
        prec.append((d["xy"], r, ok, ok8))
    runs = Counter()
    for r in range(0, HMAX - 9):
        for q in aper.get(r, {}).get("cov", ()):
            runs[q] += 1
    named = set()
    for d in alerts:
        if any(d["xy"] in aper.get(rr, {}).get("cov", ()) for rr in (d["r"] - 1, d["r"])):
            named.add(d["xy"])
    res["precision"] = [sum(1 for x in prec if x[2]), sum(1 for x in prec if x[3]), len(prec)]
    res["recall16"] = [sum(1 for q, k in runs.items() if k >= 16 and q in named), sum(1 for q, k in runs.items() if k >= 16)]
    res["bad_alerts"] = [[list(x[0]), x[1]] for x in prec if not x[2]][:10]
    # mines of the arm (cost)
    mines = [d for d in dls if d["k"] == "cover" and d["s"] == "mine" and d["r"] <= 300]
    ours = [l for l in actx.life if l["team"] == S and l["kind"] in C.BASE]
    res["mines300"] = len(mines)
    cost = 0.0
    for d in mines:
        cost += int(d["kv"].get("mc", 0)) + 0.01 * sum(C.BASE[l["kind"]] for l in ours if d["r"] < l["born"] <= 300)
    res["cost"] = round(cost, 2)
    res["m4"] = sum(1 for d in dls if d["k"] == "cover" and d["s"] == "after" and int(d["kv"]["ti"]) < int(d["kv"]["hv"]))
    # the dividing spike in the base
    if g["map"] == "oresund":
        res["div"] = None
        return res
    E = cutlib.other(S)
    recs = cutlib.analyze(base_p, S)
    harv = recs.get("harv", recs) if isinstance(recs, dict) else recs
    cand = []
    for rec in (harv.values() if isinstance(harv, dict) else harv):
        cuts = rec.get("cuts") or []
        if not cuts:
            continue
        cu = cuts[0]
        if cu.get("r", 999) > 150 or cu.get("cause") != "spike" or not cu.get("spike"):
            continue
        sp = cu["spike"]
        t = (sp["x"], sp["y"])
        rp = sp["born"]
        if sp.get("d_core") != 2 or t not in bper.get(rp - 1, {}).get("cov_ns", ()):
            continue
        cand.append((rp, sp["id"], t, (rec["x"], rec["y"]), cu["r"], sp.get("placer")))
    if not cand:
        res["div"] = None
        return res
    cand.sort()
    rp, sid, t, _, _, placer = cand[0]
    H = sorted(set(c[3] for c in cand if c[1] == sid))
    last_r = max(aper)
    div = {"rp": rp, "tile": list(t), "H": [list(h) for h in H], "cut_r": min(c[4] for c in cand if c[1] == sid)}
    # H of the arm: the base's cut harvesters that stand in the arm at r_p - 1 (the arm's play differs from the react round on;
    # a harvester the arm never built is no harvester of this scene there)
    H = [h for h in H if h in aper.get(rp - 1, {}).get("harv", ())]
    div["H_arm"] = [list(h) for h in H]
    if not H:
        div.update({"class": "gone_in_arm", "gain": 0.0, "last_r": max(aper)})
        res["div"] = div
        return res
    sp_arm = any(t in aper.get(rr, {}).get("esp", ()) for rr in range(rp, rp + 10))
    h_arm = all(h in aper.get(rp + 9, {}).get("conn", ()) for h in H) if rp + 9 in aper else None
    h_base = all(h in bper.get(rp + 9, {}).get("conn", ()) for h in H) if rp + 9 in bper else None
    mine_on = t in aper.get(rp - 1, {}).get("mine", ())
    div.update({"spike_in_arm": sp_arm, "H_conn_arm": h_arm, "H_conn_base": h_base, "mine_at_rp1": mine_on})
    # K1 mine kills of the placer (R-MIN-08)
    kills = [e for e in actx.D["events"] if e[1] == "mine" and len(e) > 3 and e[3] == placer and e[0] <= rp + 9]
    div["placer_mine_killed"] = bool(kills)
    if h_arm is None:
        div["class"] = "a5"
    elif not sp_arm and h_arm:
        div["class"] = "undist" if h_base else "hit"
    else:
        # why not: the window of the arm's DL lines for the tile
        r0 = rp - 1
        while r0 - 1 in aper and t in aper[r0 - 1]["cov"]:
            r0 -= 1
        in_cov = t in aper.get(rp - 1, {}).get("cov", ()) or t in aper.get(rp - 2, {}).get("cov", ())
        tl = [d for d in dls if d["xy"] == tuple(t) and d["k"] == "cover" and r0 - 1 <= d["r"] <= rp - 1]
        heard = [d for d in tl if d["s"] == "heard"]
        skips = [d["kv"].get("why") for d in tl if d["s"] == "skip"]
        waits = [d for d in tl if d["s"] == "wait"]
        rt = []
        for turn_r, turn in enumerate(decode.read_replay(arm_p).get("turns", [])):
            if rp - 1 <= turn_r <= rp + 5:
                for u in turn.get("updates", []):
                    bo = u.get("bot_output")
                    if bo and bo.get("id") == placer and bo.get("stdout"):
                        rt += [l for l in bo["stdout"].splitlines() if l.startswith("PUPPET_RETRY")]
        div.update({"window": [r0, rp - 1], "in_cov": in_cov, "heard": [(d["r"], d["kv"].get("m")) for d in heard],
                    "skips": skips, "waits": [(d["r"], d["kv"].get("st"), d["kv"].get("kw")) for d in waits], "retry": rt[:3]})
        if mine_on and sp_arm:
            div["class"] = "U_rule_mine_and_spike"
        elif not sp_arm and not h_arm:
            div["class"] = "a1" if rt else "U_other_cut"
        elif not in_cov:
            div["class"] = "nt"
        elif heard and rp - 1 < heard[0]["r"] + int(heard[0]["kv"].get("m", 0)) + 2:
            div["class"] = "a2"
        elif any(s in ("ti", "wait") for s in skips) or any(x["kv"].get("kw") == "ti" for x in waits):
            div["class"] = "a3"
        elif any(x["kv"].get("st") in ("defend", "emergency", "hold", "squad") for x in waits):
            div["class"] = "a4"
        elif any(s in ("queue", "noidle", "outranked", "spiked", "refuse", "untarget") for s in skips):
            div["class"] = "q_" + next(s for s in skips if s in ("queue", "noidle", "outranked", "spiked", "refuse", "untarget"))
        elif heard:
            div["class"] = "U_heard_no_mine"
        else:
            div["class"] = "U_no_reason"
    # cost rule (FIRST, r300)
    gain = 0.0
    for h in H:
        a = sum(1 for rr in range(rp, 301) if h in aper.get(rr, {}).get("conn", ()))
        b = sum(1 for rr in range(rp, 301) if h in bper.get(rr, {}).get("conn", ()))
        gain += 2.5 * (a - b)
    div["gain"] = gain
    div["last_r"] = last_r
    res["div"] = div
    return res


def main():
    gs, _ = common.load13("fresh")
    jobs, incl = [], {}
    for g in gs:
        assert g["map"] not in common.SEEN_FORBID and not g["holdout"]
        p = os.path.join(HERE, "runs_fresh", g["gid"] + ".json")
        if not os.path.isfile(p):
            continue
        j = json.load(open(p))
        if j.get("error"):
            incl[g["gid"]] = "error " + j["error"]
            continue
        idn = j["identity_off"][-1]
        ok = idn["first_divergence"] is None and idn["result"][0] == idn["result"][1] and idn["rounds"][0] == idn["rounds"][1]
        incl[g["gid"]] = "ok" if ok else "identity divergence %s" % idn["first_divergence"]
        if ok and g["map"] != "oresund":
            jobs.append((g, j))
    print("$ FLORENT_SCRATCH=$F python3 -I %s (%d of %d games: finished, readable map, not held out, identity off = server, non-oresund)" % (
        os.path.relpath(__file__, c9.ROOT), len(jobs), len(gs)))
    with Pool(int(os.environ.get("PRE13_JOBS", "3"))) as pool:
        rows = pool.map(analyze, jobs)
    json.dump({"rows": rows, "inclusion": incl}, open(os.path.join(HERE, "pre13_rows.json"), "w"), indent=1, default=list)
    nonore = rows
    pa = sum(x["precision"][0] for x in nonore)
    p8 = sum(x["precision"][1] for x in nonore)
    pn = sum(x["precision"][2] for x in nonore)
    rn = sum(x["recall16"][0] for x in nonore)
    rd = sum(x["recall16"][1] for x in nonore)
    print("\nknowledge of the cover tiles (arm PKG4_K1B26), %d games: precision %d / %d = %.1f%% (window r-8..r %d = %.1f%%); recall16 %d / %d = %.1f%%; m4 %d" % (
        len(nonore), pa, pn, 100.0 * pa / max(1, pn), p8, 100.0 * p8 / max(1, pn), rn, rd, 100.0 * rn / max(1, rd), sum(x["m4"] for x in rows)))
    cls = Counter()
    hits = Counter()
    rowsd = [x for x in nonore if x.get("div")]
    print("\n(ㄱ) frame, %d games, %d with a dividing spike:" % (len(nonore), len(rowsd)))
    for x in sorted(rowsd, key=lambda x: (x["opp"], x["map"], x["gid"])):
        d = x["div"]
        cls[d["class"]] += 1
        if d["class"] == "hit":
            hits[x["opp"]] += 1
        print("  %-8s %-8s %s rp=%3d tile=%s H=%d class=%-22s spike_in_arm=%s H_arm=%s H_base=%s gain=%.1f cost=%.1f mine_kill=%s %s" % (
            x["opp"], x["map"], x["gid"][:8] + x["gid"][-2:], d["rp"], tuple(d["tile"]), len(d["H"]), d["class"], d.get("spike_in_arm"), d.get("H_conn_arm"),
            d.get("H_conn_base"), d["gain"], x["cost"], d.get("placer_mine_killed"),
            "" if d["class"] in ("hit", "undist") else "window=%s heard=%s skips=%s waits=%s retry=%d" % (
                d.get("window"), d.get("heard"), d.get("skips"), d.get("waits"), len(d.get("retry") or []))))
    print("  classes:", dict(cls))
    print("  hits per opponent:", dict(hits))
    hit_games = [x for x in rowsd if x["div"]["class"] == "hit"]
    cmiss = sum(1 for x in hit_games if x["div"]["gain"] < x["cost"])
    print("  cost rule (FIRST, r300): hit games %d, gain < cost in %d" % (len(hit_games), cmiss))
    print("\nmines <= r300 per game:", sorted(x["mines300"] for x in nonore))


if __name__ == "__main__":
    main()
