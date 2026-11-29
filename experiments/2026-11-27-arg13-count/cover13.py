"""cover13: the counts of selection argument 13 (chain cuts near our core). Stage-2 counting, no verdict.

One pass per game over the 70 server games of the cut count (35 PKG2 = v27 window, 35 v20 holdn window; the same list,
asserts and holdout guards as experiments/2026-11-27-cut-count/run_ours.py). oresund is decoded (for the firing band) but
its spikes are 0 (cut count extra.md). For our side S and the opponent side O, per round:
  chain_S(r)  = our belts in the core reach (graphfeat.flow_graph after turn r), as cutlib's chain history
  E(r)        = cover set: empty tiles (no building), not wall/void, outside our core 4x4 block (R-SPK-02), Chebyshev <= 4 from
                our core tiles, 8-adjacent to chain_S(r)  (= cutlib.cover's candidate set)
  E58(r)      = the same at Chebyshev 5..8 (where a blocked attacker could shift to)
Per enemy spike (born rp): contact (8-adjacent to chain_S(rp-1)), in E(rp-1), consecutive rounds in E before rp, placer
(build_action), the placer's track over [rp-15, rp], its last approach a (first round of the run of rounds with Chebyshev <= 3
to the spike tile ending at rp), the placer's stand tile class at rp, whether it ended a turn on an E tile in [a, rp] (a mine
there would have killed it if it does not test the tile: R-MIN-08), our nearest builder's moves to a build stand of the tile at
a, our turrets/spikes built near it in [rp, rp+20] (the base's duel and defend answers), its death.
Per game: the union of E over r <= 150 (mines a full cover lays if nothing is cleared), each tile's first E round, the scale
at that round (1 + the increments of our live entities, R-SCALE-01/04, doc:1395), the base cost of our builds after it until
r150 (the scale term), tiles of the union later built on by us (yield), ore tiles in the union.
Opponent side: its mines born <= r150, of them 8-adjacent to its own core-reach belts at Chebyshev <= 4 of its core.
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg13-count/cover13.py  -> rows13.jsonl.gz, cover13_log.txt (tee)"""
import gzip, json, os, sys, time
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
CUT = os.path.join(HERE, "..", "2026-11-27-cut-count")
MAT = os.path.join(HERE, "..", "2026-11-27-arg11-material")
sys.path.insert(0, MAT)
sys.path.insert(0, CUT)
import common27 as common  # noqa: E402
sys.path.insert(0, os.path.join(common.ROOT, "tools", "replay"))
import graphfeat as G  # noqa: E402
import common9 as c9  # noqa: E402
import cutlib  # noqa: E402

cheb = cutlib.cheb
N8, N4 = G.N8, G.N4
BELTS = ("conveyor", "splitter")
INC = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10,
       "builder_bot": 20, "gunner": 20, "sentinel": 20}                       # doc:1395, percent
BASE = {"conveyor": 3, "splitter": 6, "barrier": 3, "mine": 6, "harvester": 20, "launcher": 20, "spike": 20,
        "builder_bot": 30, "gunner": 20, "sentinel": 30}                      # doc:1366-1376
R150 = 150


def sets_for(ctx, st, g, T):
    core = ctx.core[T]
    block = ctx.block[T]
    reach = G._reach_core(g)
    chain = frozenset(t for t in reach if g["nodes"].get(t) in BELTS)
    E4, E58 = set(), set()
    for t in chain:
        for dx, dy in N8:
            q = (t[0] + dx, t[1] + dy)
            if q in st.bld or q in block:
                continue
            e = ctx.env(q)
            if e is None or e in (G.WALL, G.VOID):
                continue
            d = min(cheb(q, c) for c in core)
            if d <= 4:
                E4.add(q)
            elif d <= 8:
                E58.add(q)
    return chain, frozenset(E4), frozenset(E58)


def analyze(g0):
    path, S = g0["path"], g0["seat"]
    O = cutlib.other(S)
    ctx = cutlib.Ctx(path)
    core = ctx.core[S]
    block = ctx.block[S]

    def core_d(p):
        return min(cheb(p, q) for q in core)

    per = {}           # r -> (chain, E4, E58, ourbots{id:(x,y)}, enbots{id:(x,y)})
    opp_chain = {}
    occ_ours_born = {}
    for st in G.iter_states(path):
        r = st.r
        gS = G.flow_graph(st, S)
        ch, e4, e58 = sets_for(ctx, st, gS, S)
        ob = {e["id"]: (e["x"], e["y"]) for e in st.bots[S]}
        eb = {e["id"]: (e["x"], e["y"]) for e in st.bots[O]}
        per[r] = (ch, e4, e58, ob, eb)
        if r <= R150 + 1:
            gO = G.flow_graph(st, O)
            reachO = G._reach_core(gO)
            opp_chain[r] = frozenset(t for t in reachO if gO["nodes"].get(t) in BELTS)
    rounds = sorted(per)
    N = rounds[-1] if rounds else 0

    # scale of S per round (percent points over 100) from lifetimes
    ours = [l for l in ctx.life if l["team"] == S and l["kind"] in INC]
    def scale(r):
        return 100 + sum(INC[l["kind"]] for l in ours if l["born"] <= r and (l["died"] is None or l["died"] > r))
    builds_after = sorted((l["born"], BASE[l["kind"]]) for l in ours)

    # ---- per-game cover economics
    first_e = {}
    for r in rounds:
        if r > R150:
            break
        for q in per[r][1]:
            first_e.setdefault(q, r)
    later_ours = {}
    for l in ctx.life:
        if l["team"] == S and l["kind"] != "builder_bot":
            later_ours.setdefault((l["x"], l["y"]), []).append(l["born"])
    cov = []
    for q, r0 in first_e.items():
        sc = scale(r0)
        mine_ti = (6 * sc) // 100
        term = sum(c for (b, c) in builds_after if r0 < b <= R150) * 0.01
        yr = [b for b in later_ours.get(q, []) if r0 < b <= R150]
        cov.append({"t": q, "r0": r0, "scale": sc, "ti": mine_ti, "scale_term": round(term, 2),
                    "yield_r": min(yr) if yr else None, "ore": ctx.env(q) in (G.ORE_TI, G.ORE_V)})
    sizes = [len(per[r][1]) for r in rounds if r <= R150 and per[r][0]]

    # ---- per enemy spike
    sp_out = []
    for l in ctx.spikes[O]:
        rp = l["born"]
        t = (l["x"], l["y"])
        if rp - 1 not in per:
            continue
        ch, e4, e58, ob, eb = per[rp - 1]
        contact = any((t[0] + dx, t[1] + dy) in ch for dx, dy in N8)
        rec = {"id": l["id"], "rp": rp, "died": l["died"], "x": t[0], "y": t[1], "core_d": core_d(t), "contact": contact,
               "in_E": t in e4, "in_E58": t in e58, "n_E": len(e4), "n_E58": len(e58)}
        k = 0
        while (rp - 1 - k) in per and t in per[rp - 1 - k][1]:
            k += 1
        rec["E_run"] = k
        rec["first_E"] = next((r for r in rounds if r < rp and t in per[r][1]), None)
        ba = [b for b in ctx.build_at.get((rp, t[0], t[1]), []) if b[1] == O]
        pl = ba[0][0] if ba else None
        rec["placer"] = pl
        if pl is not None:
            track = {r: per[r][4].get(pl) for r in range(max(rp - 15, 0), rp + 1) if r in per}
            stand = track.get(rp)
            rec["stand"] = stand
            if stand is not None:
                rec["stand_cls"] = ("block" if stand in block else "E" if stand in per[rp - 1][1] else
                                    "ourbelt" if stand in per[rp - 1][0] else "other")
            a = rp
            while (a - 1) in track and track[a - 1] is not None and cheb(track[a - 1], t) <= 3:
                a -= 1
            rec["a"] = a
            rec["tau"] = rp - a
            # ended a turn on an E tile (of that round) in [a, rp]; and in [rp-15, rp]
            stepE = [r for r in range(a, rp + 1) if track.get(r) is not None and track[r] in per[r][1]]
            stepE15 = [r for r in sorted(track) if track[r] is not None and track[r] in per[r][1]]
            rec["stepE_first"] = stepE[0] if stepE else None
            rec["stepE15_first"] = stepE15[0] if stepE15 else None
            pa = track.get(a)
            rec["vis_core_a"] = bool(pa) and any((q[0] - pa[0]) ** 2 + (q[1] - pa[1]) ** 2 <= cutlib.CORE_VIS for q in core)
            rec["vis_bot_a"] = bool(pa) and ctx.visible(S, pa, a, bots_only=True)
            stands = [(t[0] + dx, t[1] + dy) for dx, dy in N4 if ctx.env((t[0] + dx, t[1] + dy)) not in (None, G.WALL, G.VOID)]
            for key, rr in (("a", a), ("rp1", rp - 1)):
                bots = per[rr][3] if rr in per else {}
                ds = [min(abs(p[0] - s[0]) + abs(p[1] - s[1]) for s in stands) for p in bots.values()] if stands else []
                rec["db_" + key] = min(ds) if ds else None
                rec["nb3_" + key] = sum(1 for d in ds if d <= 3)
            rec["nE_near_a"] = sum(1 for q in per[a][1] if pa and cheb(q, pa) <= 2) if a in per else None
        # our answers near it in [rp, rp+20]
        ans = []
        for m in ctx.life:
            if m["team"] == S and m["kind"] in ("spike", "gunner", "sentinel") and rp <= m["born"] <= rp + 20 and cheb((m["x"], m["y"]), t) <= 3:
                ans.append((m["kind"], m["born"] - rp))
        rec["answers"] = ans
        sp_out.append(rec)

    # ---- opponent own mines near its own chain at the core
    coreO = ctx.core[O]
    mO = [m for m in ctx.life if m["team"] == O and m["kind"] == "mine" and m["born"] <= R150]
    mO_entry = 0
    for m in mO:
        q = (m["x"], m["y"])
        ch = opp_chain.get(m["born"] - 1, frozenset())
        if coreO and min(cheb(q, c) for c in coreO) <= 4 and any((q[0] + dx, q[1] + dy) in ch for dx, dy in N8):
            mO_entry += 1
    tO = [m for m in ctx.life if m["team"] == O and m["kind"] in ("spike", "gunner", "sentinel") and m["born"] <= R150]
    return {"gid": g0["gid"], "arm": g0["arm"], "map": g0["map"], "team": g0["team"], "seat": S, "N": N,
            "cover": cov, "E_sizes": sizes, "spikes": sp_out, "opp_mines150": len(mO), "opp_mines150_entry": mO_entry,
            "opp_turrets150": len(tO),
            "chain_rounds150": sum(1 for r in rounds if r <= R150 and per[r][0])}


def work(g):
    t = time.time()
    res = analyze(g)
    res["sec"] = round(time.time() - t, 1)
    return res


def main():
    print("$ FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg13-count/cover13.py\n")
    gs27, _ = common.load27()
    gs20, _ = c9.load9()
    gs20 = [g for g in gs20 if g["arm"] == "holdn" and os.path.isfile(g["path"])]
    games = []
    for g in gs27 + gs20:
        assert g["map"] not in common.SEEN_FORBID, g["map"]
        assert not g["holdout"], g["gid"]
        G.refuse_holdout(g["path"], g["map"], g["team_id"])
        G.refuse_holdout(g["path"], g["map"], common.OUR_ID)
        games.append(g)
    print("games: %d (pkg2 %d, v20holdn %d)" % (len(games), len(gs27), len(gs20)))
    out = []
    with Pool(4) as p:
        for i, r in enumerate(p.imap(work, games)):
            out.append(r)
            if i % 10 == 0:
                print(i, r["gid"][:8], r["map"], r["sec"], "s", flush=True)
    with gzip.open(os.path.join(HERE, "rows13.jsonl.gz"), "wt") as f:
        for r in out:
            f.write(json.dumps(r, default=list) + "\n")
    print("done", len(out), "games; total sec", round(sum(r["sec"] for r in out), 1))


if __name__ == "__main__":
    main()
