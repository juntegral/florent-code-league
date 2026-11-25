"""ring (B1) measurements on one game: misfire checks 3.1 (마) and R3 (다) facts."""
import ast
from lib import *


def our_harvester_life(g, O, team):
    """[(birth, death|None, id, death cause)] of our harvesters on tile O."""
    out = []
    for i, b in g.born.items():
        if b[1] == "harvester" and (b[2], b[3]) == O and b[4] == team:
            d = g.died.get(i)
            out.append((b[0], d, i % 100000, removal_cause(g, i, d, team) if d is not None else None))
    return sorted(out)


def core_ring(g, team):
    cx, cy = g.core[team]
    return {(cx + dx, cy + dy) for dx in range(-1, 3) for dy in range(-1, 3) if not (0 <= dx <= 1 and 0 <= dy <= 1)}


def occ(g, r, xy):
    """kind of the building (non builder) on xy at the end of turn r, or None."""
    for i, s in at(g, r).items():
        if (s[1], s[2]) == xy and s[0] != "builder_bot":
            return s[0]
    return None


def ring_tiles(g, O):
    out = []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            q = (O[0] + dx, O[1] + dy)
            if (dx or dy) and 0 <= q[0] < g.W and 0 <= q[1] < g.H:
                out.append(q)
    return out


def first_ti_plan(g, log):
    """(round, unit id, ore) of the first logged plan on a titanium ore tile (replay env 2)."""
    best = None
    for (r, i, k, gr) in log:
        if k == "plan":
            O = (int(gr[0]), int(gr[1]))
            if g.env.get(O) == 2 and (best is None or r < best[0]):
                best = (r, i, O, ast.literal_eval(gr[3]))
    return best


def analyze(g, seat, fires, log, cache):
    en = other(seat)
    out = {"fires": []}
    fp = first_ti_plan(g, log)
    out["first_ti_plan"] = {"round": fp[0], "uid": fp[1], "ore": fp[2]} if fp else None
    fh = sorted((b[0], i, (b[2], b[3])) for i, b in g.born.items() if b[1] == "harvester" and b[4] == seat and g.env.get((b[2], b[3])) == 2)
    out["first_ti_harvester"] = {"round": fh[0][0], "tile": fh[0][2]} if fh else None
    cr = core_ring(g, seat)
    for k, (r0, label, u, O, ch) in enumerate(sorted(fires)):
        O = tuple(O)
        e = {"r": r0, "unit": label, "uid": u, "ore": O}
        e["chk1_is_first_titanium_plan_ore"] = bool(fp and fp[2] == O)
        e["chk1_is_first_titanium_harvester_tile"] = bool(fh and fh[0][2] == O)
        mine_first = sorted((r, (int(gr[0]), int(gr[1]))) for (r, i, k, gr) in log if k == "plan" and i == u and g.env.get((int(gr[0]), int(gr[1]))) == 2)
        e["chk1_is_first_titanium_plan_of_this_builder"] = bool(mine_first and mine_first[0][1] == O)
        e["first_titanium_plan_of_this_builder"] = list(mine_first[0]) if mine_first else None
        e["refire"] = any(f[0] < r0 and tuple(f[3]) == O for f in fires)
        e["harvester_life_on_O"] = our_harvester_life(g, O, seat)
        sp_p = spikes_near(g, r0 - 1, O, en)
        sp_n = spikes_near(g, r0, O, en)
        e["chk2_enemy_spike_adjacent_true"] = [len(sp_p), len(sp_n)]
        e["chk2_known_approx"] = sum(1 for s in set(sp_p) | set(sp_n) if known_at(g, s, r0, seat, cache))
        # the plan that fired: jobs with 'b'
        plan = [p for p in log if p[2] == "plan" and p[0] == r0 and p[1] == u and (int(p[3][0]), int(p[3][1])) == O]
        jobs = ast.literal_eval(plan[0][3][3]) if plan else []
        bj = [(x, y) for (kk, x, y) in jobs if kk == "b"]
        e["plan_barrier_jobs"] = bj
        e["plan_jobs"] = len(jobs)
        e["plan_conveyor_tiles"] = [(x, y) for (kk, x, y) in jobs if kk == "c"]
        # barriers actually placed on those tiles within 60 rounds
        placed = {}
        for r in range(r0, min(g.n, r0 + 61)):
            for (i, kind, x, y, t) in g.ev[r]["placed"]:
                if kind == "barrier" and t == seat and (x, y) in bj and (x, y) not in placed:
                    placed[(x, y)] = r
        e["barriers_built_in_60"] = {"%d,%d" % q: r for q, r in placed.items()}
        e["k_planned"], e["k_built_in_60"] = len(bj), len(placed)
        wq = min(g.n - 1, r0 + 60)
        unb = {}
        for q in bj:
            if q not in placed:
                o = None
                for i_, s_ in at(g, wq).items():
                    if (s_[1], s_[2]) == q and s_[0] != "builder_bot":
                        o = [s_[0], s_[4]]
                unb["%d,%d" % q] = o
        e["unbuilt_tiles_occupant_at_window_end"] = unb
        e["ring_complete_round"] = max(placed.values()) if len(placed) == len(bj) and bj else None
        # builder fate and attack in the window
        w_end = min(g.n - 1, r0 + 60)
        alive = all(u in at(g, r) for r in range(r0, w_end + 1))
        dead_r = next((r for r in range(r0, w_end + 1) if u not in at(g, r)), None)
        hurt = [r for r in range(r0, w_end + 1) for (i, d) in g.ev[r]["hp"] if i == u and d < 0]
        e["builder_dead_round_in_window"] = dead_r
        e["builder_hp_loss_rounds"] = hurt[:5]
        e["game_ended_before_window_end"] = g.n - 1 < r0 + 60
        e["chk3_ring_all_built_60"] = (len(placed) == len(bj)) if bj else None   # barriers by us on every planned tile
        e["chk3_exempt_builder_lost_or_attacked"] = (not alive) or bool(hurt)
        still_free = [q for q in unb if unb[q] is None]
        e["chk3_planned_tiles_still_free_at_window_end"] = still_free
        e["chk3_barriers_all_built_by_us"] = len(placed) == len(bj) if bj else None
        e["chk3_misfire"] = bool(bj) and bool(still_free) and alive and not hurt and not e["game_ended_before_window_end"]
        # free ring tiles (env empty, no building, not our core ring) at r0+60
        fr = []
        for q in ring_tiles(g, O):
            if g.env.get(q) == 0 and q not in cr and occ(g, w_end, q) is None:
                fr.append(q)
        e["free_ring_tiles_at_window_end"] = fr
        # chk4 trapped: builder cannot reach any tile within Chebyshev 2 of our core
        cx, cy = g.core[seat]
        homes = [(cx + dx, cy + dy) for dx in range(-2, 4) for dy in range(-2, 4)]
        trap = []
        mn = None
        for r in range(r0, w_end + 1):
            s = at(g, r).get(u)
            if not s:
                break
            p = (s[1], s[2])
            sz = region_size(g, r, p, 60)
            mn = sz if mn is None else min(mn, sz)
            if sz < 12 and bfs_len(g, r, p, [q for q in homes if ok_tile(g, q, blockers(g, r))]) is None:
                trap.append(r)
        e["chk4_min_region_size_cap60"] = mn
        e["chk4_trapped_rounds"] = trap[:10]
        e["chk4_trapped"] = len(trap) >= 3
        # R3 (다): enemy builders/spikes near the ring after the fire
        near = {"builder_cheb2": None, "builder_cheb1": None, "spike_cheb2": None, "spike_cheb1": None}
        free_when = {}
        for r in range(r0, min(g.n, r0 + 400)):
            for i, s in at(g, r).items():
                if s[4] != en:
                    continue
                d = cheb((s[1], s[2]), O)
                if s[0] == "builder_bot":
                    for key, lim in (("builder_cheb2", 2), ("builder_cheb1", 1)):
                        if d <= lim and near[key] is None:
                            near[key] = r
                            free_when[key] = [q for q in ring_tiles(g, O) if g.env.get(q) == 0 and q not in cr and occ(g, r, q) is None]
                elif s[0] == "spike":
                    for key, lim in (("spike_cheb2", 2), ("spike_cheb1", 1)):
                        if d <= lim and near[key] is None:
                            near[key] = r
                            free_when[key] = [q for q in ring_tiles(g, O) if g.env.get(q) == 0 and q not in cr and occ(g, r, q) is None]
        e["r3_first_enemy_near"] = near
        e["r3_free_ring_tiles_then"] = free_when
        # ring barriers of ours lost (removed) after the fire
        lost = [(r, q) for r in range(r0, min(g.n, r0 + 400)) for (i, st) in g.ev[r]["removed"] if st[0] == "barrier" and st[4] == seat and (st[1], st[2]) in ring_tiles(g, O) for q in [(st[1], st[2])]]
        e["ring_barriers_lost"] = lost[:8]
        out["fires"].append(e)
    return out
