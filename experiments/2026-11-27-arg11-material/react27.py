"""Items 6, 7, 8 of the arg11 material (docs/selection-argument-11.md 13.2 harm, 7.2 M2, 7.3 / 12.4 R1-R4), from the runs of run27.py (pairs nom1 = M1 off,
nom2 = M2 off; the arm of both = pkg2log; FROM = min(r_div) - 1, both arms play the react puppet from FROM; pair with react_from None = neither leaves the server
game, arm = cf = the server game). Facts only.
  harm (13.2, same-puppet frame: arm = pkg2log react run, cf = nom1log react run): r150 connected titanium harvesters (graphfeat), whether the first divergence
       (r_part) is a ring action (the arm's first `ring mine` / `ring job` / `mine_yield` DL line at r_part or r_part - 1), titanium-harvester spike deaths in
       [r_part, 150] and in the whole game, harm candidate = arm r150 < cf r150 and the first divergence is a ring action and equal spike deaths in [r_part, 150].
  M2 (7.2): per game with a `rekill open` in the pkg2log counted run: the first open (r_o, tile); in the server view (arm = the server game, cf = nom2log react)
       and the same-puppet view (arm = pkg2log react, cf = nom2log react): our titanium harvester on the tile within r_o + 40, connected (graphfeat) for
       r_c .. r_c + 4, cf has none on the tile in the window; miss facts: enemy building on the tile, new enemy spike on the 8 neighbours, game end, died to a spike
       again (ring state), task_drop / ghost skip DL lines at the tile.
  R1  new enemy spikes in [ring end(done), +40] within Chebyshev 6 of our core and next to one of our belts, arm vs cf, counted in the same windows (the arm's
       done rings), per game pair; R2  per complete-ring harvester scene (server game): an enemy spike at Chebyshev 2 of the harvester that is next to one of its ring
       tiles in [r_c, r_c + 40], and rounds from a ring mine's erasure to the next enemy spike on that tile; R3  our ring mines that killed enemy builders;
       R4  approaches to a ring-complete harvester (an enemy builder within Chebyshev 2 of it in [r_c, r_c + 40]) that left without standing on a ring tile or placing
       a building within Chebyshev 1 of the harvester (and not dying), arm vs cf at the same harvester tiles.
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg11-material/react27.py > react27.md  (also react27.json)"""
import glob, json, os, re, sys
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common27 as common  # noqa: E402
import lib27 as L  # noqa: E402
import ni27  # noqa: E402
import ga27  # noqa: E402
import graphfeat as GF  # noqa: E402

WORK = common.WORK27
TEAMS = ["EMPEROR Tung", "Pantheon", "Torsko", "Cookie SE", "Erebus"]
ACTS = ("ring mine", "ring job", "mine_yield")


def paths(gid, pair, which):
    d = os.path.join(WORK, gid)
    if pair.get("react_from") is None:
        base = "rec_pkg2log" if which == "arm" else ("rec_nom1log" if pair["_tag"] == "nom1" else "rec_nom2log")
        # neither arm leaves the server game: the cf IS the arm (record runs identical to the server game)
        base = "rec_pkg2log"
    else:
        key = "arm_react_replay" if which == "arm" else "cf_react_replay"
        base = pair[key][:-len(".replay26")]
    return os.path.join(d, base + ".replay26"), os.path.join(d, base + ".err")


def game_of(g, path, err):
    return L.Game(g, path, err)


def conn_at(path, seat, rounds):
    out = {}
    last = max(rounds)
    for st in GF.iter_states(path):
        if st.r in rounds:
            fl, conn = GF.flow_features(st, seat)
            out[st.r] = fl["connected_ti"]
        if st.r >= last:
            break
    return out


def ti_spike_deaths(G):
    out = []
    for (x, y), recs in G.T.blds.items():
        if G.T.env(x, y) != "ore_titanium":
            continue
        for h in recs:
            if h[2] == "harvester" and h[3] == G.us and h[1] is not None:
                sd = G.spike_death(h, (x, y))
                if sd:
                    out.append((sd["r_death"], (x, y)))
    return sorted(out)


def first_act(G):
    for d in sorted(G.L, key=lambda d: d["r"]):
        if d["what"] in ACTS or d["what"] in ("mine yield",):
            return d["r"], d["what"]
    return None, None


def harm(g, run):
    pr = run["pairs"]["nom1"]
    pr["_tag"] = "nom1"
    pa, ea = paths(g["gid"], pr, "arm")
    pc, ec = paths(g["gid"], pr, "cf")
    assert g["map"] not in common.SEEN_FORBID
    GA, GC = game_of(g, pa, ea), game_of(g, pc, ec)
    ca = conn_at(pa, g["seat"], (100, 150))
    cc = ca if pc == pa else conn_at(pc, g["seat"], (100, 150))
    rp = pr.get("r_part")
    ra, wa = first_act(GA)
    da, dc = ti_spike_deaths(GA), ti_spike_deaths(GC)
    lo = rp if rp is not None else 10 ** 9
    row = {"gid": g["gid"], "team": g["team"], "map": g["map"], "react_from": pr.get("react_from"), "r_part": rp, "first_act": [ra, wa],
           "ring_first": rp is not None and ra is not None and ra in (rp, rp - 1),
           "arm_r100": ca.get(100), "cf_r100": cc.get(100), "arm_r150": ca.get(150), "cf_r150": cc.get(150),
           "spike_deaths_arm_total": len(da), "spike_deaths_cf_total": len(dc),
           "spike_deaths_arm_part_150": sum(1 for r, _ in da if lo <= r <= 150), "spike_deaths_cf_part_150": sum(1 for r, _ in dc if lo <= r <= 150),
           "rounds": [len(GA.T.bots) and GA.T.turns, GC.T.turns], "result": pr.get("result")}
    row["same_game"] = rp is None
    row["r150_present"] = row["arm_r150"] is not None and row["cf_r150"] is not None
    row["harm_candidate"] = bool(row["r150_present"] and row["arm_r150"] < row["cf_r150"] and row["ring_first"]
                                 and row["spike_deaths_arm_part_150"] == row["spike_deaths_cf_part_150"])
    row["r150_lower_arm"] = bool(row["r150_present"] and row["arm_r150"] < row["cf_r150"])
    row["r150_higher_arm"] = bool(row["r150_present"] and row["arm_r150"] > row["cf_r150"])
    return row


def conn_series(path, seat, tile, a, b):
    out = {}
    for st in GF.iter_states(path):
        if st.r >= a:
            g = GF.flow_graph(st, seat)
            reach = GF._reach_core(g)
            out[st.r] = (tile in reach and g["nodes"].get(tile) == "harvester")
        if st.r >= b:
            break
    return out


def m2_view(g, G, path, cfG, cfpath, r_o, tile):
    """Facts of the first reopen in one arm replay `path` (game object G) against the nom2 cf (game object cfG)."""
    T, us, them = G.T, G.us, G.them
    hi = r_o + 40
    out = {"arm_rounds": T.turns, "cf_rounds": cfG.T.turns}
    hs = [h for h in G.harvesters(tile) if r_o <= h[0] <= hi]
    out["arm_harvester_born_in_window"] = [(h[0], h[1]) for h in hs]
    cfh = [h for h in cfG.harvesters(tile) if h[0] <= hi and (h[1] is None or h[1] >= r_o)]
    out["cf_harvester_in_window"] = [(h[0], h[1]) for h in cfh]
    if hs:
        h = hs[0]
        c = conn_series(path, G.g["seat"], tile, h[0], min(hi + 10, T.turns - 1))
        rc = next((q for q in sorted(c) if c[q]), None)
        out["connected_first"] = rc
        out["stays_5"] = bool(rc is not None and all(c.get(q) for q in range(rc, rc + 5)) and rc + 4 <= T.turns - 1)
        out["h_death"] = h[1]
        out["h_spike_death"] = bool(G.spike_death(h, tile))
        rgs = [r for r in G.rings if r["O"] == tile and r["r0"] >= r_o - 40]
        out["rings"] = [(r["r0"], r["end_r"], r["why"], r["k"]) for r in rgs]
        out["hit"] = bool(out["stays_5"] and not cfh)
        out["indistinguishable"] = bool(out["stays_5"] and cfh)
    else:
        out["hit"] = False
        eb = [(rp_, kind) for rp_, rr, kind, team, i in T.blds.get(tile, ()) if team == them and rp_ >= r_o and rp_ <= hi]
        out["enemy_bld_on_tile"] = eb[:2]
        sp = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx or dy:
                    for rp_, rr, kind, team, i in T.blds.get((tile[0] + dx, tile[1] + dy), ()):
                        if kind == "spike" and team == them and r_o <= rp_ <= hi:
                            sp.append(rp_)
        out["new_enemy_spike_8n"] = sorted(sp)[:3]
        out["game_end_in_window"] = T.turns - 1 < hi
    return out


def main():
    print("$ python3 -I experiments/2026-11-27-arg11-material/react27.py > experiments/2026-11-27-arg11-material/react27.md\n")
    gs, _ = common.load27()
    runs = {}
    for f in glob.glob(os.path.join(HERE, "runs", "*_game_*.json")):
        r = json.load(open(f))
        runs[r["gid"]] = r
    assert len(runs) == 35
    # ---------- item 6 harm
    H = []
    for g in gs:
        assert not g["holdout"] and g["map"] not in common.SEEN_FORBID
        H.append(harm(g, runs[g["gid"]]))
    print("## 6. harm (13.2): arm pkg2log react vs PKG2_NOM1 react, same puppet\n")
    print("| game | opponent | map | FROM / r_part | first act line | ring first | r100 arm / cf | r150 arm / cf | Ti spike deaths [r_part,150] arm / cf | total arm / cf | result arm / cf (winner, rounds) | harm candidate |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    Cn = defaultdict(Counter)
    for r in H:
        c = Cn[r["team"]]
        c["games"] += 1
        c["same_game_no_divergence"] += r["same_game"]
        c["r150_present"] += r["r150_present"]
        c["arm_lower_r150"] += r["r150_lower_arm"]
        c["arm_higher_r150"] += r["r150_higher_arm"]
        c["equal_r150"] += int(r["r150_present"] and r["arm_r150"] == r["cf_r150"])
        c["harm_candidate"] += r["harm_candidate"]
        c["first_div_ring_action"] += r["ring_first"]
        c["first_div_not_ring_action"] += int(r["r_part"] is not None and not r["ring_first"])
        c["sum_r150_arm"] += r["arm_r150"] or 0
        c["sum_r150_cf"] += r["cf_r150"] or 0 if r["r150_present"] else 0
        c["sum_r150_arm_present"] += (r["arm_r150"] or 0) if r["r150_present"] else 0
        c["spike_deaths_arm_total"] += r["spike_deaths_arm_total"]
        c["spike_deaths_cf_total"] += r["spike_deaths_cf_total"]
        c["spike_deaths_arm_part_150"] += r["spike_deaths_arm_part_150"]
        c["spike_deaths_cf_part_150"] += r["spike_deaths_cf_part_150"]
        res = r["result"] or {}
        print("| %s | %s | %s | %s / %s | %s | %s | %s / %s | %s / %s | %d / %d | %d / %d | %s / %s | %s |" % (
            r["gid"][:8] + r["gid"][-2:], r["team"], r["map"], r["react_from"], r["r_part"], r["first_act"], r["ring_first"], r["arm_r100"], r["cf_r100"],
            r["arm_r150"], r["cf_r150"], r["spike_deaths_arm_part_150"], r["spike_deaths_cf_part_150"], r["spike_deaths_arm_total"], r["spike_deaths_cf_total"],
            (res.get("arm") or {}).get("winner") if res else "same", (res.get("cf") or {}).get("winner") if res else "same", r["harm_candidate"]))
    print("\nper opponent (counts over the 7 games; r150 sums over games where both runs reach r150):\n")
    keys = ["games", "same_game_no_divergence", "first_div_ring_action", "first_div_not_ring_action", "r150_present", "arm_higher_r150", "equal_r150", "arm_lower_r150",
            "harm_candidate", "sum_r150_arm_present", "sum_r150_cf", "spike_deaths_arm_part_150", "spike_deaths_cf_part_150", "spike_deaths_arm_total", "spike_deaths_cf_total"]
    print("| quantity | " + " | ".join(TEAMS) + " | all |")
    print("|---|" + "---|" * (len(TEAMS) + 1))
    for k in keys:
        print("| %s | %s | %d |" % (k, " | ".join(str(Cn[t][k]) for t in TEAMS), sum(Cn[t][k] for t in TEAMS)))
    # ---------- item 7 M2
    print("\n## 7. M2 (7.2): first reopen per game; server view = the server game vs nom2 react; same-puppet view = pkg2log react vs nom2 react\n")
    M2 = []
    from count27 import game_counts  # noqa: E402
    for g in gs:
        gid = g["gid"]
        Gs = game_of(g, g["path"], os.path.join(WORK, gid, "rec_pkg2log.err"))
        opens = sorted([d for d in Gs.L if d["what"] == "rekill open"], key=lambda d: d["r"])
        if not opens:
            continue
        o = opens[0]
        r_o, tile = o["r"], o["xy"]
        pr = runs[gid]["pairs"]["nom2"]
        pr["_tag"] = "nom2"
        row = {"gid": gid, "team": g["team"], "map": g["map"], "opens": [(d["r"], d["xy"]) for d in opens], "first": [r_o, tile], "react_from": pr.get("react_from"), "r_part": pr.get("r_part")}
        pc, ec = (os.path.join(WORK, gid, pr["cf_react_replay"]), os.path.join(WORK, gid, pr["cf_react_replay"][:-len(".replay26")] + ".err")) if pr.get("react_from") is not None else (g["path"], os.path.join(WORK, gid, "rec_pkg2log.err"))
        GC = game_of(g, pc, ec)
        row["cf_is_server_game"] = pr.get("react_from") is None
        row["server_view"] = m2_view(g, Gs, g["path"], GC, pc, r_o, tile)
        if pr.get("react_from") is not None:
            pa, ea = paths(gid, pr, "arm")
            GA = game_of(g, pa, ea)
            row["samepuppet_view"] = m2_view(g, GA, pa, GC, pc, r_o, tile)
        # DL at the tile
        row["task_drops_at_tile_after"] = [(d["r"], d["what"]) for d in []]
        err = open(os.path.join(WORK, gid, "rec_pkg2log.err"), errors="replace").read().splitlines()
        td, gs_ = [], []
        for l in err:
            m = re.match(r"^DL task_drop (\S+) r(\d+) b\S+ u\d+ (\d+),(\d+) ", l)
            if m and (int(m.group(3)), int(m.group(4))) == tuple(tile) and r_o <= int(m.group(2)) <= r_o + 60:
                td.append((int(m.group(2)), m.group(1)))
            m = re.match(r"^DL commit claim ghost skip ore=\((\d+),(\d+)\) w=\d+ r=(\d+)", l)
            if m and (int(m.group(1)), int(m.group(2))) == tuple(tile) and r_o <= int(m.group(3)) <= r_o + 60:
                gs_.append(int(m.group(3)))
        row["task_drops_at_tile_r_o_to_+60"] = td
        row["ghost_skips_at_tile_r_o_to_+60"] = gs_
        M2.append(row)
    print("| game | opponent | map | opens (r, tile) | first | FROM / r_part | server view: harvester born in window / connected first / stays 5 / hit / indistinguishable | miss facts (server view) | same-puppet view: hit / indist. | task_drop at tile | ghost skip at tile |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    mc = defaultdict(Counter)
    for r in M2:
        sv = r["server_view"]
        sp = r.get("samepuppet_view") or {}
        miss = "" if sv.get("arm_harvester_born_in_window") else "enemy_bld %s; new_spike_8n %s; game_end %s" % (sv.get("enemy_bld_on_tile"), sv.get("new_enemy_spike_8n"), sv.get("game_end_in_window"))
        if sv.get("arm_harvester_born_in_window") and not sv.get("hit"):
            miss = "built %s; stays_5=%s; h_death %s spike_death=%s; rings %s; cf_has_harvester=%s" % (sv["arm_harvester_born_in_window"], sv.get("stays_5"), sv.get("h_death"), sv.get("h_spike_death"), sv.get("rings"), sv["cf_harvester_in_window"])
        c = mc[r["team"]]
        c["games_with_reopen"] += 1
        c["opens"] += len(r["opens"])
        c["sv_harvester_in_window"] += bool(sv.get("arm_harvester_born_in_window"))
        c["sv_hit"] += bool(sv.get("hit"))
        c["sv_indistinguishable"] += bool(sv.get("indistinguishable"))
        if sp:
            c["sp_hit"] += bool(sp.get("hit"))
            c["sp_indistinguishable"] += bool(sp.get("indistinguishable"))
        print("| %s | %s | %s | %s | %s | %s / %s | %s / %s / %s / %s / %s | %s | %s / %s | %s | %s |" % (
            r["gid"][:8] + r["gid"][-2:], r["team"], r["map"], r["opens"][:4], r["first"], r["react_from"], r["r_part"], sv.get("arm_harvester_born_in_window"), sv.get("connected_first"),
            sv.get("stays_5"), sv.get("hit"), sv.get("indistinguishable"), miss, sp.get("hit"), sp.get("indistinguishable"), r["task_drops_at_tile_r_o_to_+60"][:4], r["ghost_skips_at_tile_r_o_to_+60"][:4]))
    print("\nper opponent:", {t: dict(mc[t]) for t in TEAMS})
    # ---------- items 8: R1-R4
    print("\n## 8. opponent reaction R1-R4 (7.3, 12.4)\n")
    R1, R2, R3, R4 = [], [], [], []
    for g in gs:
        gid = g["gid"]
        run = runs[gid]
        pr = run["pairs"]["nom1"]
        pr["_tag"] = "nom1"
        pa, ea = paths(gid, pr, "arm")
        pc, ec = paths(gid, pr, "cf")
        GA, GC = game_of(g, pa, ea), (game_of(g, pa, ea) if pc == pa else game_of(g, pc, ec))
        if pc == pa:
            GC = GA
        # arm scenes: complete rings in the arm (same-puppet react run) -> windows
        rows = ni27.analyse(g, GA)
        scenes = [r for r in rows if r.get("complete")]
        # R1 windows: [ring end(done), +40] of every done ring in the arm
        wins = sorted({(r["end_r"], r["end_r"] + 40) for r in GA.rings if r["why"] == "done"})
        def r1count(G):
            T = G.T
            cores = [e for e in T.blds if False]
            core = None
            for c_ in decode_cores(g):
                core = c_
            tot = set()
            for (x, y), recs in T.blds.items():
                for rp_, rr, kind, team, i in recs:
                    if kind == "spike" and team == G.them and any(a <= rp_ <= b for a, b in wins):
                        if L.cheb((x, y), core) <= 6:
                            near_belt = False
                            for dx in (-1, 0, 1):
                                for dy in (-1, 0, 1):
                                    if dx or dy:
                                        bb = T.at(x + dx, y + dy, rp_)
                                        if bb and bb[0] in ("conveyor", "splitter") and bb[1] == G.us:
                                            near_belt = True
                            if near_belt:
                                tot.add((x, y, rp_))
            return len(tot)
        if wins:
            a_, c_ = r1count(GA), r1count(GC)
            R1.append({"gid": gid, "team": g["team"], "windows": wins, "arm": a_, "cf": c_, "same_game": pc == pa})
        # R2/R3/R4 scenes from the SERVER game (items 4 facts) for R2 and R3; R4 arm vs cf
        Gs = game_of(g, g["path"], os.path.join(WORK, gid, "rec_pkg2log.err"))
        srows = ni27.analyse(g, Gs)
        for r in srows:
            if not r.get("complete"):
                continue
            O = tuple(r["O"]); rc = r["r_c"]; hi = rc + 40
            if r["r_death"] is not None:
                hi = min(hi, r["r_death"])
            ring8 = L.ring8(O)
            T = Gs.T
            sp = []
            for (x, y), recs in T.blds.items():
                for rp_, rr, kind, team, i in recs:
                    if kind == "spike" and team == Gs.them and L.cheb((x, y), O) == 2 and any(L.cheb((x, y), t) <= 1 for t in ring8) \
                            and rp_ <= hi and (rr is None or rr >= rc):
                        sp.append(((x, y), rp_, rr))
            erased = []
            for t in ring8:
                for m in T.blds.get(t, ()):
                    if m[2] == "mine" and m[3] == Gs.us and m[1] is not None and rc <= m[1] <= hi + 20:
                        mr = Gs.mine_removal(m, t)
                        if mr["why"] in ("enemy_spike", "enemy_attack"):
                            nxt = [rp_ for rp_, rr, kind, team, i in T.blds.get(t, ()) if kind == "spike" and team == Gs.them and rp_ >= m[1]]
                            erased.append({"tile": t, "removed": m[1], "by": mr["why"], "next_spike_on_tile": min(nxt) if nxt else None,
                                           "rounds_to_spike": (min(nxt) - m[1]) if nxt else None})
            R2.append({"gid": gid, "team": g["team"], "O": O, "r_c": rc, "window": [rc, hi], "spike_c2_next_to_ring_mine": [(s[0], s[1]) for s in sp][:3], "seen": bool(sp), "erased": erased})
        # R3: every ring mine of ours that killed an enemy builder (server game)
        ringtiles = defaultdict(set)
        for rg in Gs.rings:
            for t in L.ring8(rg["O"]):
                ringtiles[t].add(rg["O"])
        kills = []
        for (x, y), recs in Gs.T.blds.items():
            for m in recs:
                if m[2] == "mine" and m[3] == Gs.us and (x, y) in ringtiles:
                    for e in Gs.mine_trig.get(m[4], ()):
                        if Gs.T.bot_team.get(e[3]) == Gs.them:
                            kills.append((e[0], (x, y)))
        R3.append({"gid": gid, "team": g["team"], "kills": sorted(kills)})
        # R4: approaches at the arm's complete-ring harvesters, arm vs cf
        def episodes(G, tile, a, b):
            T = G.T
            eps = {}
            for r in range(a, min(b, T.turns - 1) + 1):
                h = T.at(tile[0], tile[1], r)
                if not (h and h[0] == "harvester" and h[1] == G.us):
                    continue
                for bi, p in G.enemy_bots(r).items():
                    c_ = L.cheb(p, tile)
                    if c_ <= 2 and c_ >= 1:
                        eps.setdefault(bi, []).append((r, p, c_))
            res = {"approaches": 0, "stood_ring_tile": 0, "placed_near": 0, "died": 0, "left": 0}
            for bi, lst in eps.items():
                # split into visits separated by >1 round
                visits, cur = [], [lst[0]]
                for x in lst[1:]:
                    if x[0] - cur[-1][0] <= 1:
                        cur.append(x)
                    else:
                        visits.append(cur); cur = [x]
                visits.append(cur)
                for v in visits:
                    res["approaches"] += 1
                    stood = any(c_ == 1 for (_, _, c_) in v)
                    placed = any(e[0] in range(v[0][0], v[-1][0] + 1) and e[1] == "build" and e[2] == bi and L.cheb((e[3], e[4]), tile) <= 1 for e in T.events)
                    gone = T.bot_gone.get(bi)
                    died = gone is not None and gone <= v[-1][0] + 1
                    if stood: res["stood_ring_tile"] += 1
                    if placed: res["placed_near"] += 1
                    if died: res["died"] += 1
                    if not stood and not placed and not died:
                        res["left"] += 1
            return res
        for r in scenes:
            O = tuple(r["O"]); rc = r["r_c"]
            ea_ = episodes(GA, O, rc, rc + 40)
            ec_ = ea_ if GC is GA else episodes(GC, O, rc, rc + 40)
            R4.append({"gid": gid, "team": g["team"], "O": O, "r_c": rc, "arm": ea_, "cf": ec_, "same_game": GC is GA})
    # print
    print("### R1 new enemy spikes near our belts within Chebyshev 6 of our core in [ring end, +40], arm vs cf (pairs = games with a done ring in the arm)\n")
    print("| opponent | pairs | arm > cf | equal | arm < cf | spikes arm | spikes cf | pairs where the two runs are the same game |")
    print("|---|---|---|---|---|---|---|---|")
    for t in TEAMS:
        rs = [r for r in R1 if r["team"] == t]
        print("| %s | %d | %d | %d | %d | %d | %d | %d |" % (t, len(rs), sum(r["arm"] > r["cf"] for r in rs), sum(r["arm"] == r["cf"] for r in rs), sum(r["arm"] < r["cf"] for r in rs),
              sum(r["arm"] for r in rs), sum(r["cf"] for r in rs), sum(r["same_game"] for r in rs)))
    print("\n### R2 complete-ring scenes (server game): an enemy spike at Chebyshev 2 of the harvester next to a ring tile in [r_c, r_c + 40]; erasure of ring mines and rounds to the next enemy spike on the tile\n")
    print("| opponent | scenes | scenes with such a spike | ring mines erased by enemy spike/attack (in or just after window) | of those, an enemy spike later stood on the tile | rounds erasure -> spike |")
    print("|---|---|---|---|---|---|")
    for t in TEAMS:
        rs = [r for r in R2 if r["team"] == t]
        er = [e for r in rs for e in r["erased"]]
        print("| %s | %d | %d | %d | %d | %s |" % (t, len(rs), sum(r["seen"] for r in rs), len(er), sum(1 for e in er if e["next_spike_on_tile"] is not None), sorted(e["rounds_to_spike"] for e in er if e["rounds_to_spike"] is not None)))
    print("\n### R3 our ring mines that killed enemy builders (server game)\n")
    print("| opponent | games with >= 1 kill | kills | games |")
    print("|---|---|---|---|")
    for t in TEAMS:
        rs = [r for r in R3 if r["team"] == t]
        print("| %s | %d | %d | %d |" % (t, sum(1 for r in rs if r["kills"]), sum(len(r["kills"]) for r in rs), len(rs)))
    print("| all | %d | %d | %d |" % (sum(1 for r in R3 if r["kills"]), sum(len(r["kills"]) for r in R3), len(R3)))
    print("\n### R4 approaches (enemy builder within Chebyshev 1..2 of a ring-complete harvester in [r_c, r_c + 40]) that left without standing on a ring tile / placing near / dying, arm vs cf\n")
    print("| opponent | scenes | approaches arm / cf | left arm / cf | stood ring tile arm / cf | placed near arm / cf | died arm / cf | scenes same game |")
    print("|---|---|---|---|---|---|---|---|")
    for t in TEAMS:
        rs = [r for r in R4 if r["team"] == t]
        s = lambda k, w: sum(r[w][k] for r in rs)
        print("| %s | %d | %d / %d | %d / %d | %d / %d | %d / %d | %d / %d | %d |" % (t, len(rs), s("approaches", "arm"), s("approaches", "cf"), s("left", "arm"), s("left", "cf"), s("stood_ring_tile", "arm"), s("stood_ring_tile", "cf"),
              s("placed_near", "arm"), s("placed_near", "cf"), s("died", "arm"), s("died", "cf"), sum(r["same_game"] for r in rs)))
    json.dump({"harm": H, "m2": M2, "R1": R1, "R2": R2, "R3": R3, "R4": R4}, open(os.path.join(HERE, "react27.json"), "w"), indent=0, default=list)
    print("EXIT 0")


_CORES = {}


def decode_cores(g):
    """Our core's top-left tile (replay map header) as a (x, y) tuple (the 2x2 footprint's top-left; distance uses it with +0.5 ignored)."""
    import decode
    if g["gid"] not in _CORES:
        rp = decode.read_replay(g["path"])
        us = 0 if g["seat"] == "A" else 1
        for c in rp["map"]["cores"]:
            if c.get("team", 0) == us:
                p = c.get("position", {})
                _CORES[g["gid"]] = [(p.get("x", 0), p.get("y", 0))]
    return _CORES[g["gid"]]


if __name__ == "__main__":
    main()
