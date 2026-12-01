"""Items 5 and (harm of items 3-4) of argument 13 on the 70 PKG4 server games (docs/selection-argument-13.md 7.3, 7.5, 12.8, 14.3): the same-game
counterfactual of K2 (arm pkg4log vs K2 off = nok2log, both on the react puppet from FROM = the earlier divergence - 1; run13.py pairs "K2") and
the harm facts of K1 (arm vs K1 off = nok1log, pairs "K1harm") and K2. Counts only, no verdict.
Per game, K2 (7.3):
  scene       the arm's first `relink alert` <= r150 whose tile T has a LIVE upstream (Ti harvester up the line at r_a - 1, lib13.live_upstream; the
              dead-upstream alerts are "조건 밖 켜짐" and listed in game13); H = the Ti harvesters met up the line;
  fidelity    the arm's H-connected series over [r_a, r_a + 40] equals the server game's (else "조건 밖 (충실도)", still listed);
  hit facts   in the arm some h in H is connected in the core reach over more than 4 consecutive rounds inside [r_a, r_a + 40]; in the counterfactual no h
              in H is connected inside that window (H_all / H_any variants listed); "undist" = the counterfactual connects one too;
  misses      branches x1 re-cut (an enemy spike born after r_a cuts H within the window), x2 H died unconnected, x3 an enemy building on T first
              (`relink end why=occupied`), x4 other lost tile out of vision / `refuse noharv` with H dead, x5 `ti`, x6 a branch took the turn
              (`wait st=`), x7 the game ended, x8 `refuse noharv` with H alive, "design-allowed" = DL skip/heard/wait lines in the window (listed with
              them: `heard m=`), unexplained = the rest;
  cost        gain = 2.5 x sum over H of (arm conn rounds - cf conn rounds) in [r_a, r_a + 40]; cost = Ti of the arm's `relink build` lines in that window
              (DL ti0 - ti) + 0.01 x base price of our builds after each rebuilt building up to r_a + 40 (arm lifetimes, cover13.BASE).
Harm (7.5, 12.8), per game and part (K1: cover; K2: relink): arm conn Ti harvesters at r150 < cf; first divergence is a K action (r_part >= the arm's first
  `alert` line of the part); filter (나1) a Ti harvester the cf connected earlier (or the arm never connected <= r300) whose cf builder, in the arm at that round, was
  inside a job window of the part (DL heard .. last line of the (builder, tile) pair), (나2) the arm's engine balance (V3CORE T=) below the engine harvester price
  C at that round with a part action before it, (나3) `gun_blocked` lines (K1 only: counted).
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg13-material/cf13.py [--jobs 3] -> cf13_rows.json, cf13_log.txt"""
import argparse, json, os, re, sys
from collections import Counter, defaultdict
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib13 as L  # noqa: E402
common, G, cutlib, cheb, C = L.common, L.G, L.cutlib, L.cheb, L.C
V3CORE = re.compile(r"^V3CORE .* r=(\d+) .*T=(-?\d+) C=(\d+)")
WIN = 40


def upstream_h(path, S, asks):
    """{(r, tile): sorted Ti harvester tiles of S met walking up the line at the state after r - 1} (the count4.live_upstream walk, all harvesters)."""
    if not asks:
        return {}
    ctx = cutlib.Ctx(path)
    DV = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}
    dead = defaultdict(list)
    for l in ctx.life:
        if l["team"] == S and l["kind"] == "conveyor" and l["died"] is not None:
            dead[(l["x"], l["y"])].append((l["died"], l.get("dir")))
    want = defaultdict(list)
    for r, t in asks:
        want[r - 1].append(t)
    out = {}
    for st in G.iter_states(path):
        if st.r not in want:
            if st.r > max(want):
                break
            continue

        def feeds(u, cur):
            dx, dy = cur[0] - u[0], cur[1] - u[1]
            b = st.bld.get(u)
            if b is not None:
                if b["team"] != S:
                    return False
                return b["kind"] in ("harvester", "splitter") or (b["kind"] == "conveyor" and DV.get(b.get("dir")) == (dx, dy))
            ds = [x for x in dead.get(u, ()) if x[0] <= st.r]
            return bool(ds) and DV.get(max(ds)[1]) == (dx, dy)
        for t in want[st.r]:
            seen, stack, hs = {t}, [t], set()
            while stack and len(seen) < 200:
                cur = stack.pop()
                for dx, dy in G.N4:
                    u = (cur[0] + dx, cur[1] + dy)
                    if u in seen or not feeds(u, cur):
                        continue
                    seen.add(u)
                    b = st.bld.get(u)
                    if b is not None and b["kind"] == "harvester":
                        if ctx.env(u) == G.ORE_TI:
                            hs.add(u)
                        continue
                    stack.append(u)
            out[(st.r + 1, t)] = sorted(hs)
    return out


def conn_rounds(per, h, a, b):
    return sum(1 for r in range(a, b + 1) if h in per.get(r, {}).get("conn", ()))


def sustained(per, h, a, b, k=5):
    run = 0
    for r in range(a, b + 1):
        run = run + 1 if h in per.get(r, {}).get("conn", ()) else 0
        if run >= k:
            return True
    return False


def v3core(err):
    out = []
    for l in open(err, errors="replace"):
        m = V3CORE.match(l)
        if m:
            out.append((int(m.group(1)), int(m.group(2)), int(m.group(3))))
    return out


def jobs_of(dls, kind):
    """(builder entity id, tile) -> [first heard r, last line r] for the part's lines of builders."""
    w = {}
    for d in dls:
        if d["k"] != kind or d["u"] == "c":
            continue
        key = (d["uid"], d["xy"])
        a = w.setdefault(key, [d["r"], d["r"]])
        a[0] = min(a[0], d["r"]) if d["s"] == "heard" else a[0]
        a[1] = max(a[1], d["r"])
    return w


def harm(S, arm_p, cf_p, arm_err, kind, part_first, r_part):
    """the harm cell (7.5, 12.8) of the part `kind` (cover | relink): arm vs cf."""
    actx, aper = L.truth(arm_p, S, 300)
    cctx, cper = L.truth(cf_p, S, 300)
    out = {"conn150": [len(aper.get(150, {}).get("conn", ())), len(cper.get(150, {}).get("conn", ()))]}
    out["fewer"] = out["conn150"][0] < out["conn150"][1]
    out["first_div_is_part"] = bool(r_part is not None and part_first is not None and r_part >= part_first)
    dls = L.dl_lines(arm_err)
    wins = jobs_of(dls, kind)
    core = v3core(arm_err)
    # Ti harvesters (standing on Ti ore, connected at some round <= 300) of both arms
    def first_conn(per, ctx):
        fc = {}
        for r in sorted(per):
            for h in per[r]["conn"]:
                if ctx.env(h) == G.ORE_TI:
                    fc.setdefault(h, r)
        return fc
    fa, fc = first_conn(aper, actx), first_conn(cper, cctx)
    earlier = []
    for h, rc in sorted(fc.items(), key=lambda x: x[1]):
        if rc > 150:
            continue
        ra = fa.get(h)
        if ra is None or ra > rc:
            # builder in the cf
            hl = [l for l in cctx.life if l["team"] == S and l["kind"] == "harvester" and (l["x"], l["y"]) == h and l["born"] <= rc]
            if not hl:
                continue
            hb = max(hl, key=lambda l: l["born"])
            ba = [b for b in cctx.build_at.get((hb["born"], h[0], h[1]), []) if b[1] == S]
            builder = ba[0][0] if ba else None
            held = [list(k[1]) for k, v in wins.items() if k[0] == builder and v[0] <= hb["born"] <= v[1]] if builder is not None else []
            T = [x for x in core if x[0] <= hb["born"]]
            gate = (T[-1][1] < T[-1][2]) if T else None
            earlier.append({"h": list(h), "cf_conn": rc, "arm_conn": ra, "cf_built": hb["born"], "builder": builder, "builder_in_arm": bool(builder in actx.byid),
                            "held_part_job": held, "arm_T_below_C_at_build": gate})
    out["earlier"] = earlier
    out["n1"] = any(e["held_part_job"] for e in earlier)
    parts_before = [d for d in dls if d["k"] == kind and d["s"] in ("mine", "build")]
    out["n2"] = any(e["arm_T_below_C_at_build"] and any(d["r"] <= e["cf_built"] for d in parts_before) for e in earlier)
    out["gun_blocked"] = sum(1 for l in open(arm_err, errors="replace") if l.startswith("DL pkg4 gun_blocked")) if kind == "cover" else None
    out["harm_cell"] = bool(out["fewer"] and out["first_div_is_part"] and (out["n1"] or out["n2"]))
    return out


def analyze(job):
    g, j = job
    S = g["seat"]
    w = os.path.join(L.WORK, "v29", g["gid"])
    res = {"gid": g["gid"], "opp": common.short(g["team"]), "map": g["map"], "seat": S}
    idn = j["identity_pkg4"][-1]
    res["id_ok"] = bool(idn["first_divergence"] is None and j["identity_pkg4log"]["first_divergence_vs_server"] is None)
    if g["map"] == "oresund":
        return res
    # ---------------- harm of K1 and K2
    for name, key, kind, tag in (("K1harm", "K1harm", "cover", "nok1log"), ("K2harm", "K2", "relink", "nok2log")):
        p = j["pairs"][key]
        if p.get("react_from") is None:
            res[name] = {"note": "neither arm leaves the server game", "r_part": None}
            continue
        arm_p = os.path.join(w, p["arm_react"] + ".replay26")
        cf_p = os.path.join(w, p["cf_react"] + ".replay26")
        arm_err = os.path.join(w, p["arm_react"] + ".err")
        dls = L.dl_lines(arm_err)
        pf = min([d["r"] for d in dls if d["k"] == kind and d["s"] == "alert"], default=None)
        h = harm(S, arm_p, cf_p, arm_err, kind, pf, p["r_part"])
        h.update({"react_from": p["react_from"], "r_part": p["r_part"], "first_part_line": pf, "arm_vs_server_first_div": p.get("arm_react_vs_server_first_div")})
        res[name] = h
    # ---------------- K2 scene
    p = j["pairs"]["K2"]
    sc = {"scene": None}
    if p.get("react_from") is None:
        sc["note"] = "K2 off never leaves the server game (no K2 action)"
        res["k2"] = sc
        return res
    arm_p = os.path.join(w, p["arm_react"] + ".replay26")
    cf_p = os.path.join(w, p["cf_react"] + ".replay26")
    arm_err = os.path.join(w, p["arm_react"] + ".err")
    dls = L.dl_lines(arm_err)
    ra = [d for d in dls if d["k"] == "relink" and d["s"] == "alert" and d["u"] == "c" and d["r"] <= 150]
    first = {}
    for d in ra:
        first.setdefault(d["xy"], d)
    sc["alerts150"] = len(first)
    if not first:
        sc["note"] = "no relink alert <= r150 in the arm"
        res["k2"] = sc
        return res
    ups = upstream_h(arm_p, S, [(d["r"], t) for t, d in first.items()])
    live = sorted([(d["r"], t) for t, d in first.items() if ups.get((d["r"], t))])
    sc["live_alerts"] = len(live)
    sc["dead_alerts"] = len(first) - len(live)
    if not live:
        sc["note"] = "no live-upstream alert <= r150 in the arm"
        res["k2"] = sc
        return res
    r_a, T = live[0]
    H = ups[(r_a, T)]
    sc.update({"r_a": r_a, "tile": list(T), "H": [list(h) for h in H]})
    actx, aper = L.truth(arm_p, S, r_a + WIN + 12)
    cctx, cper = L.truth(cf_p, S, r_a + WIN + 12)
    sctx, sper = L.truth(g["path"], S, r_a + WIN + 12)
    win = (r_a, r_a + WIN)
    last = max(aper)
    sc["window_complete"] = last >= r_a + WIN
    ser = lambda per, h: [int(h in per.get(r, {}).get("conn", ())) for r in range(win[0], win[1] + 1)]
    sc["fidelity"] = all(ser(aper, h) == ser(sper, h) for h in H)
    arm_ok = {tuple(h): sustained(aper, h, *win) for h in H}
    cf_any = {tuple(h): any(h in cper.get(r, {}).get("conn", ()) for r in range(win[0], win[1] + 1)) for h in H}
    sc["H_arm_sustained"] = {str(k): v for k, v in arm_ok.items()}
    sc["H_cf_connected"] = {str(k): v for k, v in cf_any.items()}
    sc["hit_all"] = all(arm_ok.values()) and not any(cf_any.values())
    sc["hit_any"] = any(arm_ok[tuple(h)] and not cf_any[tuple(h)] for h in H)
    sc["undist"] = all(arm_ok.values()) and all(cf_any[tuple(h)] for h in H if arm_ok[tuple(h)])
    gain = 0.0
    for h in H:
        gain += 2.5 * (conn_rounds(aper, h, *win) - conn_rounds(cper, h, *win))
    sc["gain"] = gain
    rb = [d for d in dls if d["k"] == "relink" and d["s"] == "build" and win[0] <= d["r"] <= win[1]]
    ours = [l for l in actx.life if l["team"] == S and l["kind"] in C.BASE]
    cost = 0.0
    for d in rb:
        cost += int(d["kv"].get("ti0", 0)) - int(d["kv"].get("ti", 0))
        cost += 0.01 * sum(C.BASE[l["kind"]] for l in ours if d["r"] < l["born"] <= win[1])
    sc["cost"] = round(cost, 2)
    sc["builds_in_window"] = [[d["r"], list(d["xy"]), d["kv"].get("dir")] for d in rb]
    sc["cost_miss"] = bool(sc["hit_all"] and gain < cost)
    # ---- miss branches
    if not all(arm_ok.values()):
        O = cutlib.other(S)
        recs = cutlib.analyze(arm_p, S)
        recut = []
        for rec in recs["harv"]:
            if (rec["x"], rec["y"]) in [tuple(h) for h in H]:
                for cu in rec["cuts"]:
                    sp = cu.get("spike")
                    if cu.get("cause") == "spike" and sp and win[0] <= cu["r"] <= win[1] and sp["born"] >= r_a:
                        recut.append([cu["r"], sp["born"], [sp["x"], sp["y"]]])
        tl = [d for d in dls if d["xy"] == T and d["k"] == "relink" and r_a - 1 <= d["r"] <= win[1]]
        allk = [d for d in dls if d["k"] == "relink" and r_a - 1 <= d["r"] <= win[1]]
        hdied = [l["died"] for l in actx.life if l["team"] == S and l["kind"] == "harvester" and (l["x"], l["y"]) in [tuple(h) for h in H] and l["died"] is not None and l["died"] <= win[1]]
        tile_enemy = any(d["s"] == "end" and d["kv"].get("why") == "occupied" for d in tl)
        refuse = [(d["r"], d["kv"].get("why")) for d in tl if d["s"] == "refuse"]
        skips = [(d["r"], d["kv"].get("why")) for d in tl if d["s"] == "skip"]
        waits = [(d["r"], d["kv"].get("st"), d["kv"].get("kw")) for d in tl if d["s"] == "wait"]
        heard = [(d["r"], d["kv"].get("m")) for d in tl if d["s"] == "heard"]
        # where the arm's line from H ends at the end of the window (x4 "other lost tile out of vision" or not): walk forward from each H along the flow graph
        # of the arm's state at the window's last round; a dead end = a tile with no outgoing edge; the tile it points at (conveyor direction) is the break
        r_end = min(win[1], last)
        line_end = []
        DV = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}
        for st in G.iter_states(arm_p):
            if st.r != r_end:
                continue
            gS = G.flow_graph(st, S)
            reach = G._reach_core(gS)
            for h in H:
                seen, stack, ends = {tuple(h)}, [tuple(h)], []
                while stack:
                    u = stack.pop()
                    nxt = [q for q in gS["edges"].get(u, ()) if q != G.CORE]
                    if G.CORE in gS["edges"].get(u, ()):
                        ends.append(("core", u))
                    for q in nxt:
                        if q not in seen:
                            seen.add(q)
                            stack.append(q)
                    if not gS["edges"].get(u):
                        b = st.bld.get(u)
                        m = None
                        if b is not None and b.get("kind") == "conveyor" and DV.get(b.get("dir")):
                            m = (u[0] + DV[b["dir"]][0], u[1] + DV[b["dir"]][1])
                        ends.append(("dead_end", u, m))
                rec_ = {"h": list(h), "H_in_reach": tuple(h) in reach, "ends": []}
                for e in ends:
                    if e[0] == "core":
                        rec_["ends"].append({"kind": "core", "tile": list(e[1])})
                        continue
                    u, m = e[1], e[2]
                    d = {"kind": "dead_end", "tile": list(u), "points_at": list(m) if m else None}
                    if m:
                        d["m_in_core_vision"] = bool(L.vis6(actx.core[S], m))
                        d["m_building"] = (st.bld.get(m) or {}).get("kind")
                        d["m_building_team"] = (st.bld.get(m) or {}).get("team")
                        d["spike_beside_m"] = any(cheb(m, (e2["x"], e2["y"])) <= 1 for e2 in st.ents if e2["team"] == O and e2["kind"] == "spike")
                        d["our_conveyor_ever_on_m"] = any(l["team"] == S and l["kind"] == "conveyor" and (l["x"], l["y"]) == m for l in actx.life)
                    rec_["ends"].append(d)
                line_end.append(rec_)
            break
        sc["line_end"] = line_end
        sc["miss_facts"] = {"recut": recut, "H_died": hdied, "enemy_on_tile": tile_enemy, "refuse": refuse, "skips": skips, "waits": waits, "heard": heard,
                            "builds": sc["builds_in_window"], "ended_early": not sc["window_complete"],
                            "line_end": line_end, "dl_lines_tile": ["%s %s r%d %s" % (d["k"], d["s"], d["r"], d["rest"]) for d in tl][:40]}
        if not sc["window_complete"]:
            sc["branch"] = "x7_game_end"
        elif recut:
            sc["branch"] = "x1_recut"
        elif hdied and not any(conn_rounds(aper, h, *win) for h in H):
            sc["branch"] = "x2_H_died_unconnected"
        elif tile_enemy:
            sc["branch"] = "x3_enemy_building"
        elif any(w == "noharv" for r, w in refuse):
            sc["branch"] = "x8_noharv_H_alive" if not hdied else "x4_noharv_H_dead"
        elif any(w in ("ti",) for r, w in skips) or any(k == "ti" for r, st, k in waits):
            sc["branch"] = "x5_ti"
        elif any(st in ("defend", "emergency", "hold", "squad") for r, st, k in waits):
            sc["branch"] = "x6_branch_took_turn"
        elif not rb:
            sc["branch"] = "design_allowed_no_build" if (skips or heard or waits) else "U_no_build_no_reason"
        else:
            sc["branch"] = "U_built_not_connected"
    res["k2"] = sc
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    gs, _ = common.load13("v29")
    jobs = []
    for g in gs:
        p = os.path.join(HERE, "runs_v29", g["gid"] + ".json")
        if os.path.isfile(p):
            j = json.load(open(p))
            if not j.get("error"):
                assert g["map"] not in common.SEEN_FORBID and not g["holdout"]
                jobs.append((g, j))
    print("$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-arg13-material/cf13.py --jobs %d (%d games)" % (a.jobs, len(jobs)), flush=True)
    rows = []
    with Pool(a.jobs) as pool:
        for r in pool.imap_unordered(analyze, jobs):
            rows.append(r)
            k2 = r.get("k2") or {}
            print("%s %-8s %-8s id_ok=%s K1harm=%s K2harm=%s K2scene=%s/%s" % (
                r["gid"][:8] + r["gid"][-2:], r["opp"], r["map"], r["id_ok"], (r.get("K1harm") or {}).get("harm_cell"), (r.get("K2harm") or {}).get("harm_cell"),
                k2.get("r_a"), "hit" if k2.get("hit_all") else k2.get("branch") or k2.get("note")), flush=True)
    rows.sort(key=lambda r: r["gid"])
    json.dump(rows, open(os.path.join(HERE, "cf13_rows.json"), "w"), indent=1, default=list)


if __name__ == "__main__":
    main()
