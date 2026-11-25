"""Measurements of argument 9 per game (docs/selection-argument-9.md 13 and 13'), on the SERVER replay (truth: full information), with the
DL fire lines and the bot's own V3LOG/FOLDDBG lines read from the local warm reproduction (runs/<gid>.json, WORK9/<gid>/armlog.err).
Reuses ../2026-11-25-arg8-cf/{scene,lib,m_hold,m_ring}.py unchanged. Round convention: snapshot r = state after turn r; the bot's turn r
sees the state of snapshot r-1 (as arg8-cf). Helpers only; summaries in measure9.py."""
import ast, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg8-cf"))
from lib import *   # noqa: F401,F403  (scene.*, parse_log, hold_in_time, seen_by, known_at, ...)
import m_hold, m_ring  # noqa: E402

SPIKE_ENV_TI = 2
HP_H = 30                 # harvester max hp used by arg8's m_hold (30 - HEAL_HP check)
M_MAX = 6                 # 13' 5: stand reachable m <= 6
N8 = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
TAKE_RX = re.compile(r"ld hold take \((\d+),(\d+)\) m=(\d+) hp=(\d+) line=(\d) clear=(\d)")
FOLD_RX = re.compile(r"FOLDDBG r=(\d+) mine=(\d+) theirs=(\d+) f=(\d) folded=(\d) run=(\d+)")


def spikes_of(S, en):
    return [(i, (s[1], s[2])) for i, s in S.items() if s[0] == "spike" and s[4] == en]


def reach_of(spikes):
    out = set()
    for (_, (x, y)) in spikes:
        for dx, dy in N8:
            out.add((x + dx, y + dy))
    return out


def chain_connected_avoid(g, r, hxy, team, avoid):
    """scene.chain_connected, but conveyor/splitter tiles in `avoid` do not exist (cores stay): is there a line of H to the core with no tile in avoid."""
    S = at(g, r)
    bt = {}
    for i, s in S.items():
        if s[0] in ("conveyor", "splitter", "core") and s[4] == team:
            if s[0] == "core":
                for dx in (0, 1):
                    for dy in (0, 1):
                        bt[(s[1] + dx, s[2] + dy)] = s
            elif (s[1], s[2]) not in avoid:
                bt[(s[1], s[2])] = s
    seen = set(); fr = []
    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        q = (hxy[0] + dx, hxy[1] + dy)
        s = bt.get(q)
        if s is None:
            continue
        if s[0] == "core":
            return True
        if s[5] in VEC:
            fx, fy = VEC[s[5]]
            if s[0] == "conveyor" and (q[0] + fx, q[1] + fy) == hxy:
                continue
            if s[0] == "splitter" and (q[0] - fx, q[1] - fy) != hxy:
                continue
        seen.add(q); fr.append(q)
    while fr:
        nx = []
        for q in fr:
            s = bt[q]
            fx, fy = VEC.get(s[5], (0, 0))
            outs = [(q[0] + fx, q[1] + fy)]
            if s[0] == "splitter":
                outs += [(q[0] + fy, q[1] + fx), (q[0] - fy, q[1] - fx)]
            for o in outs:
                t = bt.get(o)
                if t is None or o in seen:
                    continue
                if t[0] == "core":
                    return True
                if t[0] == "splitter":
                    gx, gy = VEC.get(t[5], (0, 0))
                    if (o[0] - gx, o[1] - gy) != q:
                        continue
                elif t[0] == "conveyor":
                    gx, gy = VEC.get(t[5], (0, 0))
                    if (o[0] + gx, o[1] + gy) == q:
                        continue
                seen.add(o); nx.append(o)
        fr = nx
    return False


def hold_need(n_e):
    return -(-n_e * SPIKE_DMG // (SPIKE_RELOAD * HEAL_HP))


# ---------------------------------------------------------------- C1n scene (13' 5) -------------------------------------------------------
def c1n_scene(g, seat):
    """Rows (round r, harvester tile H) for every round whose state seen at the start (snapshot r-1) has an enemy spike within Chebyshev 1 of a live
    harvester of mine. Truth: conn (H's line reaches my core), clear (a line with no tile in any live enemy spike's 8-neighbourhood), m_min (walk of the
    nearest builder of mine to an orthogonal stand tile of H out of every enemy spike's reach). Knowledge (what the bot's hold_sense asks, from replay
    positions): K_seen = a builder of mine within r2 20 of every spike beside H, K_m = that builder walks <= 6, K_n1 = exactly one spike beside H
    (hold_need <= 1), K_time = hold_in_time(hp, 30, m, n_e), K_free = no other builder of mine stands on a stand tile. Not observable from a replay:
    the builder being in the squad or answering an emergency (reported as 'unobserved')."""
    en = other(seat)
    rows = []
    for r in range(1, g.n):
        S = at(g, r - 1)
        harv = [(i, (s[1], s[2]), s[3]) for i, s in S.items() if s[0] == "harvester" and s[4] == seat]
        if not harv:
            continue
        spikes = spikes_of(S, en)
        if not spikes:
            continue
        reach = reach_of(spikes)
        blk = None
        bl = [(i, (s[1], s[2])) for i, s in S.items() if s[0] == "builder_bot" and s[4] == seat]
        for (hid, hxy, hp) in harv:
            adj = [(i, xy) for (i, xy) in spikes if xy != hxy and cheb(xy, hxy) <= 1]
            if not adj:
                continue
            if blk is None:
                blk = blockers(g, r - 1)
            conn = chain_connected(g, r - 1, hxy, seat)[0]
            clear = chain_connected_avoid(g, r - 1, hxy, seat, reach) if conn else False
            stands = [(hxy[0] + dx, hxy[1] + dy) for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0))]
            stands = [q for q in stands if ok_tile(g, q, blk) and q not in reach]
            n_e = len(adj)
            cand = []
            for (bid, bxy) in bl:
                m = 0 if bxy in stands else (bfs_len(g, r - 1, bxy, stands) if stands else None)
                seen_all = all((sxy[0] - bxy[0]) ** 2 + (sxy[1] - bxy[1]) ** 2 <= VIS_R2_BUILDER for (_, sxy) in adj)
                free = not any(o != bid and oxy in stands for (o, oxy) in bl)
                cand.append({"b": bid, "m": m, "seen": seen_all, "free": free})
            ms = [c["m"] for c in cand if c["m"] is not None]
            m_min = min(ms) if ms else None
            kn = [c for c in cand if c["seen"] and c["m"] is not None and c["m"] <= M_MAX and n_e == 1 and c["free"] and
                  hold_in_time(hp, HP_H, c["m"], n_e)]
            rows.append({"r": r, "H": hxy, "hp": hp, "n_e": n_e, "spikes": [(i % 100000, xy) for (i, xy) in adj], "conn": conn, "clear": clear,
                         "stands": len(stands), "m_min": m_min,
                         "truth": bool(conn and clear and m_min is not None and m_min <= M_MAX),
                         "K_seen": any(c["seen"] for c in cand), "K_seen_m": any(c["seen"] and c["m"] is not None and c["m"] <= M_MAX for c in cand),
                         "K": bool(kn), "K_builders": [c["b"] % 100000 for c in kn]})
    return rows


def episodes(rows, gap=2):
    """group the scene rows of one H into episodes (rounds with a spike beside it; gaps <= `gap` rounds merge)."""
    out = []
    byH = {}
    for x in rows:
        byH.setdefault(x["H"], []).append(x)
    for H, L in byH.items():
        L.sort(key=lambda x: x["r"])
        cur = [L[0]]
        for x in L[1:]:
            if x["r"] - cur[-1]["r"] <= gap + 1:
                cur.append(x)
            else:
                out.append((H, cur)); cur = [x]
        out.append((H, cur))
    return sorted(out, key=lambda t: t[1][0]["r"])


def parse_takes_log(path):
    out = []
    if not os.path.isfile(path):
        return out
    for ln in open(path, errors="replace"):
        m = re.match(r"V3LOG r=(\d+) id=(\d+) num=(\S+) pos=\((\d+),(\d+)\) (.*)", ln.rstrip("\n"))
        if not m:
            continue
        for part in m.group(6).split("; "):
            mm = TAKE_RX.search(part)
            if mm:
                out.append({"r": int(m.group(1)), "id": int(m.group(2)), "H": (int(mm.group(1)), int(mm.group(2))), "m": int(mm.group(3)),
                            "hp": int(mm.group(4)), "line": int(mm.group(5)), "clear": int(mm.group(6))})
    return out


def c1n_analyze(g, seat, run, errpath):
    en = other(seat)
    fires = [[d[0], d[2], d[3], tuple(d[4]), d[7]] for d in run["dl"] if d[5] == "line.heal" and d[6] == "harvester_hold"]
    takes = [f for f in fires if f[4] == "heal"]
    log = parse_log(errpath) if os.path.isfile(errpath) else []
    tl = parse_takes_log(errpath)
    cache = {}
    res = {"n_fires_dl": len(takes), "n_keep_dl": len(fires) - len(takes)}
    res["b"] = m_hold.analyze(g, seat, fires, log, cache) if takes else {"takes": [], "keeps": []}
    scene = c1n_scene(g, seat)
    eps = episodes(scene)
    take_by_H = {}
    for f in takes:
        take_by_H.setdefault(tuple(f[3]), []).append(f[0])
    res["scene_rounds"] = len({x["r"] for x in scene if x["truth"]})
    res["scene_rows"] = len(scene)
    out_eps = []
    for (H, L) in eps:
        r_start = L[0]["r"]
        st = [x for x in L if x["truth"]]
        kt = [x for x in L if x["truth"] and x["K"]]
        ep = {"H": H, "r_start": r_start, "r_end": L[-1]["r"], "n_rows": len(L), "n_e_first": L[0]["n_e"],
              "truth_rows": len(st), "truth_K_rows": len(kt), "first_truth": st[0]["r"] if st else None, "first_truth_K": kt[0]["r"] if kt else None,
              "conn_first": L[0]["conn"], "clear_first": L[0]["clear"], "m_min_first": L[0]["m_min"]}
        tk = sorted(take_by_H.get(H, []))
        ep["takes_in_episode"] = [t for t in tk if r_start - 1 <= t <= L[-1]["r"] + 2]
        if kt:
            rk = kt[0]["r"]
            ep["taken_within_2"] = any(rk - 0 <= t <= rk + 2 or (r_start - 1 <= t <= rk) for t in tk)
            ep["missed"] = not ep["taken_within_2"]
            ep["first_take_after_K"] = next((t for t in tk if t >= rk), None)
            # what the knowing builders did at rk..rk+2 (action names from the server replay actions)
            acts = {}
            for b in kt[0]["K_builders"]:
                full = [i for i in at(g, rk - 1) if i % 100000 == b]
                if full:
                    acts[str(b)] = [g.acts.get(seat, {}).get(str(rr), {}).get(str(full[0])) for rr in range(rk, rk + 3)]
            ep["K_builder_acts_rk..rk+2"] = acts
        out_eps.append(ep)
    res["episodes"] = out_eps
    res["n_episodes"] = len(eps)
    res["n_episodes_truth"] = sum(1 for e in out_eps if e["truth_rows"])
    res["n_episodes_truth_K"] = sum(1 for e in out_eps if e["truth_K_rows"])
    res["n_missed"] = sum(1 for e in out_eps if e.get("missed"))
    # misfires by truth and knowledge branch, per take. The bot's turn r of seat B sees the other seat's turn-r actions, seat A's does not, and a
    # replay snapshot holds whole turns: truth is read at both snapshots r0-1 and r0 (spikes alive at either count), a take is a truth misfire when
    # (conn and clear) fail at BOTH snapshots (misfire_any_snapshot: at least one).
    tk_rows = []
    for e in res["b"]["takes"]:
        r0 = e["r"]; H = tuple(e["H"]); u = e["uid"]
        spk_u = {i: xy for (i, xy) in spikes_of(at(g, r0 - 1), en) + spikes_of(at(g, r0), en)}
        spk = list(spk_u.items())
        known = [(i, xy) for (i, xy) in spk if known_at(g, i, r0, seat, cache)]
        kn_ids = {i for (i, _) in known}
        reach_all = reach_of(spk)
        reach_kn = reach_of(known)
        sn = {}
        for tag, s_ in (("prev", r0 - 1), ("now", r0)):
            conn = chain_connected(g, s_, H, seat)[0]
            clear_t = chain_connected_avoid(g, s_, H, seat, reach_all) if conn else False
            clear_k = chain_connected_avoid(g, s_, H, seat, reach_kn) if conn else False
            adj = [(i, xy) for (i, xy) in spikes_of(at(g, s_), en) if xy != H and cheb(xy, H) <= 1]
            sn[tag] = {"conn": conn, "clear": clear_t, "known_clear": clear_k, "adj": len(adj), "ok": bool(conn and clear_t)}
        lg = next((x for x in tl if x["r"] == r0 and x["id"] == u and x["H"] == H), None)
        row = {"r": r0, "H": H, "uid": u % 100000, "snap": sn,
               "adj_spikes_true": max(sn["prev"]["adj"], sn["now"]["adj"]),
               "truth_conn": sn["prev"]["conn"] or sn["now"]["conn"], "truth_clear": sn["prev"]["clear"] or sn["now"]["clear"],
               "known_clear": sn["prev"]["known_clear"] or sn["now"]["known_clear"],
               "log_line": lg["line"] if lg else None, "log_clear": lg["clear"] if lg else None, "log_m": lg["m"] if lg else None,
               "truth_misfire_start": not (sn["prev"]["ok"] or sn["now"]["ok"]),
               "misfire_any_snapshot": not (sn["prev"]["ok"] and sn["now"]["ok"]),
               "no_adjacent_spike_true": sn["prev"]["adj"] == 0 and sn["now"]["adj"] == 0,
               "unknown_spikes_total": len([1 for (i, xy) in spk if i not in kn_ids]),
               "chain_first_disconnected": e.get("chain_first_disconnected"), "end": e["end"], "rounds_held": e["rounds_held"],
               "chain_connected_rounds": e["chain_connected_rounds"], "chain_rounds": e["chain_rounds"], "first_take_of_H_scene": e.get("first_take_of_H_scene")}
        row["knowledge_branch"] = bool(row["truth_misfire_start"] and lg and lg["line"] == 1 and lg["clear"] == 1)
        if row["misfire_any_snapshot"]:
            bad = sn["prev"] if not sn["prev"]["ok"] else sn["now"]
            row["why"] = "chain not connected (truth)" if not bad["conn"] else "line tile in a live enemy spike's reach (truth); known-spike reach clear=%s" % bad["known_clear"]
        c = e.get("chain_first_disconnected")
        row["held_after_disconnect"] = (e["end"][1] - c) if c is not None else None
        row["misfire_duration"] = bool(c is not None and e["end"][1] - c > SPIKE_RELOAD)
        tk_rows.append(row)
    res["takes"] = tk_rows
    return res


def c1n_hit(ga, gc, seat, row, e, cfj):
    """first take (13' 5 and 6): hit test at r = max(s+9, r_fire)+4. Returns a dict of facts and the category by 13' 6."""
    en = other(seat)
    out = {"r_fire": e["r"], "H": tuple(e["H"]), "r_div": cfj.get("r_div")}
    if "s" not in e:
        out["cat"] = "no enemy spike beside H at the take (truth, snapshots r-1 and r)"; return out
    s = e["s"]; rev = e["r_eval"]
    out["s"] = s; out["r_eval"] = rev
    sp = sorted(m_hold.spikes_near(ga, e["r"] - 1, tuple(e["H"]), en) + m_hold.spikes_near(ga, e["r"], tuple(e["H"]), en), key=lambda i: ga.born[i][0])
    sid = sp[0] if sp else None
    out["spike0"] = sid % 100000 if sid else None
    d = ga.died.get(sid) if sid else None
    out["spike0_died"] = d
    out["spike_alive_to_s9"] = d is None or d > s + 9
    rr_a = min(rev, ga.n - 1)
    out["arm_eval_round_used"] = rr_a
    h_a = m_hold.harv_at(ga, rr_a, tuple(e["H"]), seat)
    out["arm_H_alive"] = bool(h_a)
    conn_all = all(chain_connected(ga, rr, tuple(e["H"]), seat)[0] for rr in range(e["r"], rr_a + 1) if m_hold.harv_at(ga, rr, tuple(e["H"]), seat))
    out["arm_chain_connected_through_r"] = conn_all
    if gc is None:
        out["cat"] = "no counterfactual (%s)" % (cfj.get("note") or cfj.get("error") or "missing"); return out
    rr_c = min(rev, gc.n - 1)
    out["cf_eval_round_used"] = rr_c
    h_c = m_hold.harv_at(gc, rr_c, tuple(e["H"]), seat)
    out["cf_H_alive"] = bool(h_c)
    out["cf_H_first_gone"] = next((rr for rr in range(e["r"], gc.n) if not m_hold.harv_at(gc, rr, tuple(e["H"]), seat)), None)
    out["arm_H_first_gone"] = next((rr for rr in range(e["r"], ga.n) if not m_hold.harv_at(ga, rr, tuple(e["H"]), seat)), None)
    out["arm_n"], out["cf_n"] = ga.n, gc.n
    out["eval_clamped"] = [rr_a != rev, rr_c != rev]
    if cfj.get("r_div") is not None and cfj["r_div"] < e["r"]:
        out["cat"] = "excluded (r_div < r_fire: base diverged before the fire)"; return out
    if not out["spike_alive_to_s9"]:
        out["cat"] = "구분 안 됨 (spike gone before s+9)"; return out
    if row.get("truth_misfire_start") or row.get("misfire_duration"):
        out["cat"] = "잘못 켜짐 (not counted as hit/miss)"; return out
    if out["arm_H_alive"] and not out["cf_H_alive"] and out["arm_chain_connected_through_r"]:
        out["cat"] = "적중 (local)"
    else:
        out["cat"] = "빗나감 (scene stood, arm not better: arm_H_alive=%s cf_H_alive=%s chain_conn=%s)" % (out["arm_H_alive"], out["cf_H_alive"], out["arm_chain_connected_through_r"])
    return out


# ---------------------------------------------------------------- B1 -------------------------------------------------------------------------
def b1_analyze(g, seat, run, errpath, base=None):
    """B1 per game: fires = DL (chain.plan, ring, barrier). `base`: tracked SERVER replay of the base-window game of the same cell when the seat is
    the same (else None)."""
    en = other(seat)
    fires = [[d[0], d[2], d[3], tuple(d[4]), d[7]] for d in run["dl"] if d[5] == "chain.plan" and d[6] == "ring"]
    log = parse_log(errpath) if os.path.isfile(errpath) else []
    cache = {}
    res = {"n_fires": len(fires), "fires_rows": fires[:12]}
    if not fires:
        return res
    res["b"] = m_ring.analyze(g, seat, fires, log, cache)
    out = []
    for e in res["b"]["fires"]:
        O = tuple(e["ore"]); r0 = e["r"]
        bj = [tuple(q) for q in e["plan_barrier_jobs"]]
        fb = False
        if not bj:
            # ring decided later than the plan event (ring_later path, dec_claim.ring_seen) or no plan line at the fire round: the ring tiles are the barriers
            # of mine placed within Chebyshev 1 of the ore during [fire, fire+60]
            bj = sorted({(b[2], b[3]) for i, b in g.born.items() if b[1] == "barrier" and b[4] == seat and cheb((b[2], b[3]), O) <= 1 and r0 <= b[0] <= r0 + 60})
            fb = True
        pm = [gr[2] for (rr, ii, kk, gr) in log if kk == "plan" and rr == r0 and (int(gr[0]), int(gr[1])) == O]
        pb = sorted((rr, gr[2]) for (rr, ii, kk, gr) in log if kk == "plan" and rr <= r0 and (int(gr[0]), int(gr[1])) == O)
        rc = e["ring_complete_round"] if not fb else (max(b[0] for i, b in g.born.items() if b[1] == "barrier" and b[4] == seat and (b[2], b[3]) in bj and r0 <= b[0] <= r0 + 60) if bj else None)
        row = {"plan_mode": pm[:2], "last_plan_event_for_ore": list(pb[-1]) if pb else None, "r_fire": r0, "ore": O, "is_first_ti_plan": e["chk1_is_first_titanium_plan_ore"], "is_first_ti_harvester_tile": e["chk1_is_first_titanium_harvester_tile"],
               "planned": len(bj), "plan_from_log": not fb, "built_in_60": e["k_built_in_60"] if not fb else len(bj),
               "ring_complete_round": rc, "ring_complete_le_20": rc is not None and rc <= 20,
               "harvester_life": e["harvester_life_on_O"]}
        # ring tiles standing at each snapshot: our barrier on every planned tile
        def standing(r):
            S = at(g, r)
            have = {(s[1], s[2]) for s in S.values() if s[0] == "barrier" and s[4] == seat}
            return all(q in have for q in bj)
        # spikes beside H (Chebyshev 1, not on O) born after the fire
        mis = []; early = []
        for i, b in g.born.items():
            if b[1] == "spike" and b[4] == en and cheb((b[2], b[3]), O) <= 1 and (b[2], b[3]) != O and b[0] >= r0 - 1:
                st = standing(b[0] - 1) if bj else False
                (mis if st else early).append({"spike": i % 100000, "tile": (b[2], b[3]), "born": b[0], "tile_in_plan": (b[2], b[3]) in bj, "ring_all_standing_before": st})
        row["spikes_beside_H_all_ring_standing"] = mis       # misfire (8.1 mechanism)
        row["spikes_beside_H_ring_incomplete"] = early
        # enemy came: builder within Chebyshev 2 of O or spike within Chebyshev 3 of O, from the fire round on
        came = None
        for r in range(max(r0, 0), g.n):
            for i, s in at(g, r).items():
                if s[4] != en:
                    continue
                d = cheb((s[1], s[2]), O)
                if (s[0] == "builder_bot" and d <= 2) or (s[0] == "spike" and d <= 3):
                    came = (r, s[0], d); break
            if came:
                break
        row["enemy_came"] = came
        life = e["harvester_life_on_O"]
        row["H_loss_round"] = next((d for (b, d, i, c) in life if d is not None), None)
        row["H_loss_cause"] = next((c for (b, d, i, c) in life if d is not None), None)
        row["H_first_birth"] = life[0][0] if life else None
        rl = e["ring_barriers_lost"]
        row["ring_barrier_first_lost"] = rl[0] if rl else None
        row["rounds_ring_loss_to_H_loss"] = (row["H_loss_round"] - rl[0][0]) if (rl and row["H_loss_round"] is not None and rl[0][0] <= row["H_loss_round"]) else None
        # base window same seat
        if base is not None:
            bl = m_ring.our_harvester_life(base, O, seat)
            bl_loss = next((d for (b, d, i, c) in bl if d is not None), None)
            row["base_H_life_on_O"] = bl
            row["base_H_loss_round"] = bl_loss
            if bl_loss is not None:
                rr = bl_loss + 9
                row["arm_alive_at_base_loss_plus9_round"] = rr
                row["arm_game_rounds"] = g.n
                row["arm_H_alive_at_base_loss_plus9"] = bool(m_hold.harv_at(g, min(rr, g.n - 1), O, seat)) and rr <= g.n - 1
                row["arm_ended_before"] = rr > g.n - 1
        else:
            row["base_H_life_on_O"] = "seat differs or no base game"
        out.append(row)
    res["fires"] = out
    return res


# ---------------------------------------------------------------- E3 -------------------------------------------------------------------------
def ti_counts(g, team):
    """per snapshot r: harvesters of `team` standing on a titanium ore tile (replay env 2), the pre-registered local truth (e3_misfire.py)."""
    out = []
    for r in range(g.n):
        out.append(sum(1 for s in g.snaps[r].values() if s[0] == "harvester" and s[4] == team and g.env.get((s[1], s[2])) == SPIKE_ENV_TI))
    return out


def e3_analyze(g, seat, run, errpath):
    en = other(seat)
    mine = ti_counts(g, seat); theirs = ti_counts(g, en)
    ev = sorted([d for d in run["dl"] if d[5] == "strike" and d[6] == "fold"], key=lambda d: d[0])
    starts = [d[0] for d in ev if d[7] == "fold_start"]
    ends = [d[0] for d in ev if d[7] == "fold_end"]
    dbg = {}
    if os.path.isfile(errpath):
        for ln in open(errpath, errors="replace"):
            m = FOLD_RX.search(ln)
            if m:
                dbg[int(m.group(1))] = tuple(int(x) for x in m.groups()[1:])
    # birth rounds per Ti-ore tile of my harvesters
    tile_births = {}
    for i, b in g.born.items():
        if b[1] == "harvester" and b[4] == seat and g.env.get((b[2], b[3])) == SPIKE_ENV_TI:
            tile_births.setdefault((b[2], b[3]), []).append((b[0], i))
    res = {"n_starts": len(starts), "n_ends": len(ends), "starts": starts, "ends": ends, "mine_final": mine[-1], "theirs_final": theirs[-1], "rounds": g.n}
    rows = []
    for k, s0 in enumerate(starts):
        e0 = next((e for e in ends if e > s0), None)
        end = e0 if e0 is not None else g.n - 1
        n_s = lambda arr, r: arr[min(max(r, 0), g.n - 1)]  # noqa: E731
        mt, tt = n_s(mine, s0), n_s(theirs, s0)
        mt1, tt1 = n_s(mine, s0 - 1), n_s(theirs, s0 - 1)
        d = dbg.get(s0)
        row = {"start": s0, "end": e0, "mine_truth": mt, "theirs_truth": tt, "mine_truth_prev": mt1, "theirs_truth_prev": tt1,
               "bot_mine": d[0] if d else None, "bot_theirs": d[1] if d else None,
               "misfire_start": mt >= tt, "misfire_start_prev": mt1 >= tt1}
        # duration: longest run of rounds in [s0, end) with truth mine >= theirs, total
        run_len = best = tot = 0
        for r in range(s0, end):
            if n_s(mine, r) >= n_s(theirs, r):
                run_len += 1; tot += 1; best = max(best, run_len)
            else:
                run_len = 0
        row["lead_rounds_total"] = tot; row["lead_longest_run"] = best; row["fold_rounds"] = max(0, end - s0)
        row["misfire_duration"] = best > 4
        # start round of the longest lead run (for the duration branch: what the bot counted then)
        run_len = 0; bst = 0; bst_start = None
        for r in range(s0, end):
            if n_s(mine, r) >= n_s(theirs, r):
                run_len += 1
                if run_len > bst:
                    bst = run_len; bst_start = r - run_len + 1
            else:
                run_len = 0
        row["lead_run_start"] = bst_start
        # cause branches (flags; for misfire_start and misfire_duration alike, at the start)
        causes = []
        if d is not None:
            if d[1] > tt:
                causes.append("dead_enemy_harvester_kept (bot theirs %d > truth %d)" % (d[1], tt))
            if mt > d[0]:
                young = [(b, i % 100000) for T, L in tile_births.items() for (b, i) in L if b <= s0 and (g.died.get(i) is None or g.died.get(i) > s0) and s0 - b <= 8]
                reb = [(T, L) for T, L in tile_births.items() if len(L) >= 2 and any(b <= s0 and (g.died.get(i) is None or g.died.get(i) > s0) for (b, i) in L[1:])]
                if young:
                    causes.append("R_DONE_lag (truth mine %d > bot %d; my Ti harvesters born within 8 rounds: %s)%s" % (mt, d[0], young, " tie" if mt == tt else ""))
                if reb:
                    causes.append("rebuilt_harvester_without_R_DONE (tiles with a later birth: %s)" % [T for T, L in reb])
                if not young and not reb:
                    causes.append("other (truth mine %d > bot %d, no young/rebuilt harvester)" % (mt, d[0]))
        row["cause_flags"] = causes
        # the same cause test at the first round of the longest lead run when the fold lasted > 4 rounds into a lead (duration branch)
        dcauses = []
        if row["misfire_duration"] and row["lead_run_start"] is not None:
            rl = row["lead_run_start"]
            mtl, ttl = n_s(mine, rl), n_s(theirs, rl)
            row["duration_run_start_truth"] = [mtl, ttl]
            bs = dbg.get(rl)
            row["duration_run_start_bot"] = list(bs[:2]) if bs else None
            f0 = next((rr_ for rr_ in range(rl, end + 8) if rr_ in dbg and dbg[rr_][2] == 0), None)     # first round the bot's own test says "not behind"
            row["bot_first_not_behind_round"] = f0
            row["lag_truth_lead_to_bot_not_behind"] = (f0 - rl) if f0 is not None else None
            row["rounds_bot_not_behind_to_fold_end"] = (e0 - f0) if (e0 is not None and f0 is not None) else None
            if bs is not None:
                if bs[1] > ttl:
                    dcauses.append("dead_enemy_harvester_kept (bot theirs %d > truth %d at r%d)" % (bs[1], ttl, rl))
                if mtl > bs[0]:
                    young = [(b, i % 100000) for T, L in tile_births.items() for (b, i) in L if b <= rl and (g.died.get(i) is None or g.died.get(i) > rl) and rl - b <= 8]
                    reb = [T for T, L in tile_births.items() if len(L) >= 2 and any(b <= rl and (g.died.get(i) is None or g.died.get(i) > rl) for (b, i) in L[1:])]
                    if young:
                        dcauses.append("R_DONE_lag (truth mine %d > bot %d at r%d; born within 8: %s)%s" % (mtl, bs[0], rl, young, " tie" if mtl == ttl else ""))
                    if reb:
                        dcauses.append("rebuilt_harvester_without_R_DONE (tiles %s)" % reb)
                    if not young and not reb:
                        dcauses.append("other (truth mine %d > bot %d)" % (mtl, bs[0]))
        row["duration_cause_flags"] = dcauses
        rows.append(row)
    res["folds"] = rows
    res["n_misfire_start"] = sum(1 for x in rows if x["misfire_start"])
    res["n_misfire_duration"] = sum(1 for x in rows if x["misfire_duration"])
    return res
