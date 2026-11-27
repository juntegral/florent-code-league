"""pre4: the local pre-send stops of argument 13 (docs/selection-argument-13.md 12.1, 12.3 (다), 12.6 (마), 12.7, 14.3) on the
v20 holdn window (35 server games, the K1 counts on the 30 non-oresund ones), from the runs of run4.py (the (ㄱ) frame: arm
PKG4_K1B26 + LOG, base BASE26 + LOG, both on the record puppet and from FROM = the arm's first divergence - 1 on the react
puppet, argument 11 14). No verdict: the counts and the pass / fail of each stop as the argument wrote it. Nothing is tuned.

Truth (12.6 (다), 12.10 12), per run and round r (graphfeat states after turn r, our side S):
  live(r)        belts forward-reachable from a Ti harvester of S in the core reach (policy13.live_paths)
  deliv_ent(r)   tiles from which a resource stack moved into a core tile of S in rounds r-3..r (FLOW_WINDOW 4) and whose stack
                 started on a Ti ore tile (the resource id's first move; decode distribute_resources moves)
  deliv(r)       deliv_ent(r) and the live(r) tiles whose flow reaches one of them (fix13.entries_of)
  cover(r)       tiles at Chebyshev 2 of our 2x2 core, no building, not wall / void, no enemy spike among the 8 neighbours,
                 8-adjacent to deliv(r)
  conn(p, r)     our harvester on tile p stands at r and p is in the core reach
Stops (12.1; any one stops K1: the arm then goes without K1, PKG4_NOK1):
  (가) cost: among the games with a (ㄱ) hit, gain < cost in more than half. FIRST (12.7): gain = 2.5 x sum over the dividing
       spike's harvesters H of (arm conn rounds - base conn rounds) in [r_p, 300]; cost = the arm's K1 mines <= r300: the engine
       mine price at the build (DL `cover mine` mc=) + 0.01 x the base price of our builds after the mine up to r300 (arm
       lifetimes; cover13.BASE)
  (나) (ㄱ) hit opponents < 2
  (다) (ㄱ) unexplained misses > 0
  (라) precision < 90% (alert tiles that are cover(r-1) or cover(r)) or recall < 81% ("mine_any": tiles with >= 16 cover rounds
       <= r300, named by a `cover alert` while a cover tile, r-1 / r); on the 30 non-oresund games (K1 is off on the economy map
       by design, world_home.py:90)
The dividing spike (7.2, 12.7): in the base run, the first spike cut <= r150 (cutlib.analyze: a connected Ti harvester cut, the
removed tile's cause a spike) whose spike tile was at Chebyshev 2 and in cover(r_p - 1) of the base without the spike rule (the
spike is not there yet; another enemy spike beside it is allowed) - the earliest r_p in the game; H = the harvesters it cut first.
(ㄱ) hit: in the arm no enemy spike stands on the tile in [r_p, r_p + 9] and every H is conn at r_p + 9; not a hit when the base
also has every H conn at r_p + 9 (구분 안 됨). H counts only the harvesters that stand in the arm at r_p - 1 (none: gone_in_arm,
the arm's play built other harvesters after the react round; not a scene of this frame). Misses, explained (7.2, 12.6 (나)): a1 the arm's opponent placed elsewhere
(PUPPET_RETRY of the placer in [r_p - 1, r_p + 5]) and H is cut, a2 late (r_p - 1 < h + m + 2, h = first `cover heard` of the tile
before r_p, m its walk), a3 ti (`skip why=ti|wait` or `wait kw=ti` in the window), a4 a branch took the turn (`wait st=defend|
emergency|hold|squad`), a5 the game ended, q / ni / sp / rf (`skip why=queue|noidle|outranked|spiked|refuse|untarget`), nt the
tile was no cover tile of the arm at r_p - 1 (the design names it not); unexplained: anything else (a mine on the tile and a spike
there, no DL reason in the window, ...). The window is from the arm's last first-cover round of the tile before r_p to r_p - 1.
  FLORENT_SCRATCH=<scratch>/florent python3 -I experiments/2026-11-27-build-pkg4/pre4.py  -> pre4_log.txt (stdout), pre4_rows.json"""
import json, os, re, sys
from collections import Counter, defaultdict
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-27-arg13-count"))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-27-arg13-fix"))
os.environ.setdefault("ARG13_H", "150")
os.environ.setdefault("PKG3SRV", "-")   # fix13 reads it at import; only its entries_of is used here
import cover13 as C  # noqa: E402
import policy13 as P  # noqa: E402
import fix13  # noqa: E402
G, cutlib = C.G, C.cutlib
import common9 as c9  # noqa: E402  (cover13 put its folder on the path; chdir ROOT)
import decode  # noqa: E402
cheb = cutlib.cheb
WORK = os.path.join(c9.SCRATCH, "pkg4", "srv")
HMAX = 310
OPP = ["EMPEROR", "Pantheon", "Torsko", "Cookie", "Erebus"]
short = lambda t: next(o for o in OPP if t.startswith(o))
DLX = re.compile(r"^DL pkg4 (\S+) (\S+) r(\d+) (\S+) u(\d+) (-?\d+),(-?\d+) ?(.*)$")
RETRY = re.compile(r"PUPPET_RETRY r(\d+) id(\d+) ")


def dl_lines(err):
    out = []
    for l in open(err, errors="replace"):
        m = DLX.match(l.rstrip("\n"))
        if m:
            kv = dict(x.split("=", 1) for x in m.group(8).split() if "=" in x)
            out.append({"k": m.group(1), "s": m.group(2), "r": int(m.group(3)), "u": m.group(4), "xy": (int(m.group(6)), int(m.group(7))),
                        "kv": kv})
    return out


def truth(path, S):
    """Per round <= HMAX: live, deliv, cover (12.6 (다)), conn tiles (our harvesters in reach), enemy spikes, buildings."""
    ctx = cutlib.Ctx(path)
    O = cutlib.other(S)
    core, block = ctx.core[S], ctx.block[S]

    def core_d(p):
        return min(cheb(p, q) for q in core)
    # resource stack origins and moves into our core
    rp_ = decode.read_replay(path)
    origin = {}
    into = defaultdict(set)          # r -> from-tiles of Ti stacks moved into a core tile of S
    for r, turn in enumerate(rp_.get("turns", [])):
        if r > HMAX:
            break
        for u in turn.get("updates", []):
            if "distribute_resources" in u:
                for mv in u["distribute_resources"].get("moves", []):
                    a = (mv.get("from", {}).get("x", 0), mv.get("from", {}).get("y", 0))
                    b = (mv.get("to", {}).get("x", 0), mv.get("to", {}).get("y", 0))
                    rid = mv.get("resource_id")
                    origin.setdefault(rid, a)
                    if b in core and ctx.env(origin[rid]) == G.ORE_TI:
                        into[r].add(a)
    ring2 = set()
    for (cx, cy) in core:
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                q = (cx + dx, cy + dy)
                if core_d(q) == 2:
                    ring2.add(q)
    per = {}
    for st in G.iter_states(path):
        r = st.r
        if r > HMAX:
            break
        gS = G.flow_graph(st, S)
        reach = G._reach_core(gS)
        live = P.live_paths(st, gS, reach, S, ctx)
        ent = set()
        for rr in range(r - 3, r + 1):
            ent |= into.get(rr, set())
        emap = fix13.entries_of(gS, live)
        deliv = set(ent) | set(t for t in live if emap.get(t, frozenset()) & ent)
        esp = [(e["x"], e["y"]) for e in st.ents if e["team"] == O and e["kind"] == "spike"]
        cov_ns = set()
        for q in ring2:
            if q in st.bld or q in block:
                continue
            e = ctx.env(q)
            if e is None or e in (G.WALL, G.VOID):
                continue
            if any((q[0] + dx, q[1] + dy) in deliv for dx, dy in C.N8):
                cov_ns.add(q)
        cov = set(q for q in cov_ns if not any(cheb(q, s) <= 1 for s in esp))
        harvs = set(t for t, b in st.bld.items() if b["team"] == S and b["kind"] == "harvester")
        conn = set(t for t in harvs if t in reach)
        mine = set(t for t, b in st.bld.items() if b["team"] == S and b["kind"] == "mine")
        per[r] = {"cov": cov, "cov_ns": cov_ns, "conn": conn, "harv": harvs, "esp": set(esp), "mine": mine}
    return ctx, per


def analyze(job):
    g, j = job
    S = g["seat"]
    gid = g["gid"]
    w = os.path.join(WORK, gid)
    gy = j["giyeok"]
    arm_p = os.path.join(w, gy["arm"] + ".replay26")
    base_p = os.path.join(w, gy["base"] + ".replay26")
    arm_err = os.path.join(w, gy["arm"] + ".err")
    res = {"gid": gid, "opp": short(g["team"]), "map": g["map"], "seat": S, "react_from": gy["react_from"]}
    actx, aper = truth(arm_p, S)
    bctx, bper = truth(base_p, S)
    dls = dl_lines(arm_err)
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
    gs, _ = c9.load9()
    gs = [g for g in gs if g["arm"] == "holdn" and os.path.isfile(g["path"]) and not g["holdout"]]
    jobs = []
    for g in gs:
        assert g["map"] not in c9.FORBID
        p = os.path.join(HERE, "runs", g["gid"] + ".json")
        if not os.path.isfile(p):
            continue
        j = json.load(open(p))
        if "giyeok" not in j:
            continue
        jobs.append((g, j))
    print("$ FLORENT_SCRATCH=$F python3 -I %s (%d games)" % (os.path.relpath(__file__, c9.ROOT), len(jobs)))
    with Pool(int(os.environ.get("PRE4_JOBS", "2"))) as pool:
        rows = pool.map(analyze, jobs)
    json.dump(rows, open(os.path.join(HERE, "pre4_rows.json"), "w"), indent=1, default=list)
    nonore = [x for x in rows if x["map"] != "oresund"]
    # (라)
    # oresund: K1 is off on the economy map by design (HomeState.on, world_home.py:90; argument 13 5): its truth tiles are no
    # tiles K1 would name, so (라) is counted on the 30 other games (the model's recall of 12.3 too: v20 30 games)
    pa = sum(x["precision"][0] for x in nonore)
    p8 = sum(x["precision"][1] for x in nonore)
    pn = sum(x["precision"][2] for x in nonore)
    rn = sum(x["recall16"][0] for x in nonore)
    rd = sum(x["recall16"][1] for x in nonore)
    print("\n(라) knowledge of the cover tiles, arm PKG4_K1B26, %d non-oresund games (oresund truth tiles with >= 16 rounds: %d, never named by design):" % (
        len(nonore), sum(x["recall16"][1] for x in rows if x["map"] == "oresund")))
    print("  precision: alerts on a cover tile at r-1/r %d / %d = %.1f%% (window r-8..r: %d = %.1f%%); stop if < 90%%: %s" % (
        pa, pn, 100.0 * pa / max(1, pn), p8, 100.0 * p8 / max(1, pn), "STOP" if pn and pa < 0.9 * pn else "pass"))
    print("  recall: tiles with >= 16 cover rounds (<= r300) named while a cover tile %d / %d = %.1f%%; stop if < 81%%: %s" % (
        rn, rd, 100.0 * rn / max(1, rd), "STOP" if rd and rn < 0.81 * rd else "pass"))
    print("  oresund alerts: %d (must be 0)" % sum(x["precision"][2] for x in rows if x["map"] == "oresund"))
    print("  m4 (balance after the mine < harvester price, DL after): %d" % sum(x["m4"] for x in rows))
    # (ㄱ)
    cls = Counter()
    hits = Counter()
    rowsd = [x for x in nonore if x.get("div")]
    print("\n(ㄱ) frame, %d non-oresund games, %d with a dividing spike:" % (len(nonore), len(rowsd)))
    for x in sorted(rowsd, key=lambda x: (x["opp"], x["map"])):
        d = x["div"]
        cls[d["class"]] += 1
        if d["class"] == "hit":
            hits[x["opp"]] += 1
        print("  %-8s %-8s rp=%3d tile=%s H=%d class=%-22s spike_in_arm=%s H_arm=%s H_base=%s gain=%.1f cost=%.1f %s" % (
            x["opp"], x["map"], d["rp"], tuple(d["tile"]), len(d["H"]), d["class"], d["spike_in_arm"], d["H_conn_arm"],
            d["H_conn_base"], d["gain"], x["cost"],
            "" if d["class"] in ("hit", "undist") else "window=%s heard=%s skips=%s waits=%s retry=%d" % (
                d.get("window"), d.get("heard"), d.get("skips"), d.get("waits"), len(d.get("retry") or []))))
    print("  classes:", dict(cls))
    print("  hits per opponent:", dict(hits))
    unexpl = sum(v for k, v in cls.items() if k.startswith("U_"))
    hit_games = [x for x in rowsd if x["div"]["class"] == "hit"]
    cmiss = sum(1 for x in hit_games if x["div"]["gain"] < x["cost"])
    print("\nstops (12.1):")
    print("  (가) cost misses among hit games %d / %d -> %s" % (cmiss, len(hit_games), "STOP" if hit_games and cmiss * 2 > len(hit_games) else "pass"))
    print("  (나) hit opponents %d -> %s" % (len(hits), "STOP" if len(hits) < 2 else "pass"))
    print("  (다) unexplained misses %d -> %s" % (unexpl, "STOP" if unexpl > 0 else "pass"))
    print("  (라) see above")
    print("\nmines <= r300 per non-oresund game:", sorted(x["mines300"] for x in nonore))


if __name__ == "__main__":
    main()
