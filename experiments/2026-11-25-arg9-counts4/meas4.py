"""Counts #10 (arg9 section 14.9): what happens BEFORE an enemy spike stands beside our line.
Reuses ../2026-11-25-arg9-counts/common.py (forbidden maps + holdout filtered before decoding) and ../2026-11-25-arg8-cf/scene.py.
Round convention (as meas.py): snapshot r = state after turn r; entity born at turn b is in snapshots b..d-1.
The spike set = counts2 spikes.jsonl.gz rows with harvester_rel == before or conveyor_rel == before (= counts3 part1, 5,940)."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg9-counts"))
import common  # noqa: E402,F401
import scene  # noqa: E402
from scene import cheb, VEC  # noqa: E402

CHAIN = ("conveyor", "splitter")
LINE = CHAIN + ("harvester",)
WALLVOID = (1, 5)
W_PATH = 30
W_PRE = 10
VIS = {"builder_bot": 20, "gunner": 13, "sentinel": 32, "launcher": 26, "spike": 8}   # docs/florent-docs.md:1366,1370
CORE_R2 = 36
TURRET_R2 = {"gunner": 13, "sentinel": 32}


def other(t):
    return "B" if t == "A" else "A"


def core_tiles(g, t):
    c = g.core[t]
    return [(c[0] + dx, c[1] + dy) for dx in (0, 1) for dy in (0, 1)]


def dcore(g, t, xy):
    return min(cheb(xy, q) for q in core_tiles(g, t))


def ccenter(g, t):
    c = g.core[t]
    return (c[0] + 0.5, c[1] + 0.5)


def angle_deg(v, u):
    nv, nu = math.hypot(*v), math.hypot(*u)
    if nv == 0 or nu == 0:
        return None
    c = max(-1.0, min(1.0, (v[0] * u[0] + v[1] * u[1]) / (nv * nu)))
    return math.degrees(math.acos(c))


def side_class(a):
    if a is None:
        return None
    return "front" if a <= 45 else ("flank" if a <= 135 else "back")


def seen_by(S, ours, g, xy, with_turrets):
    for i, s in S.items():
        if s[4] != ours:
            continue
        k = s[0]
        if k == "core":
            d = min((xy[0] - (s[1] + dx)) ** 2 + (xy[1] - (s[2] + dy)) ** 2 for dx in (0, 1) for dy in (0, 1))
            if d <= CORE_R2:
                return True
        elif k == "builder_bot" or (with_turrets and k in VIS):
            if (xy[0] - s[1]) ** 2 + (xy[1] - s[2]) ** 2 <= VIS[k]:
                return True
    return False


def flow(S, ours):
    """tile-level flow graph of our line at snapshot dict S. returns (edges tile->[tile or 'CORE'], harv list, line tiles)."""
    bt = {}
    ctile = set()
    harv = []
    for i, s in S.items():
        if s[4] != ours:
            continue
        if s[0] in CHAIN:
            bt[(s[1], s[2])] = s
        elif s[0] == "core":
            for dx in (0, 1):
                for dy in (0, 1):
                    ctile.add((s[1] + dx, s[2] + dy))
        elif s[0] == "harvester":
            harv.append((s[1], s[2]))

    def accepts(src, o):
        if o in ctile:
            return "CORE"
        t = bt.get(o)
        if t is None:
            return None
        fx, fy = VEC.get(t[5], (0, 0))
        if t[0] == "conveyor":
            if (o[0] + fx, o[1] + fy) == src:
                return None
            return o
        if (o[0] - fx, o[1] - fy) != src:
            return None
        return o

    edges = {}
    for q, s in bt.items():
        fx, fy = VEC.get(s[5], (0, 0))
        outs = [(q[0] + fx, q[1] + fy)]
        if s[0] == "splitter":
            outs += [(q[0] + fy, q[1] + fx), (q[0] - fy, q[1] - fx)]
        edges[q] = [a for a in (accepts(q, o) for o in outs) if a is not None]
    hedges = {}
    for h in harv:
        outs = []
        for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            a = accepts(h, (h[0] + dx, h[1] + dy))
            if a is not None:
                outs.append(a)
        hedges[h] = outs
    # d_c: reverse BFS from CORE
    rev = {}
    for q, os_ in edges.items():
        for o in os_:
            rev.setdefault(o, []).append(q)
    dc = {}
    fr = [q for q, os_ in edges.items() if "CORE" in os_]
    for q in fr:
        dc[q] = 1
    d = 1
    while fr:
        d += 1
        nx = []
        for q in fr:
            for p in rev.get(q, ()):
                if p not in dc:
                    dc[p] = d
                    nx.append(p)
        fr = nx
    # d_h: forward BFS from harvesters
    dh = {}
    fr = []
    for h, os_ in hedges.items():
        for o in os_:
            if o != "CORE" and o not in dh:
                dh[o] = 1
                fr.append(o)
    d = 1
    while fr:
        d += 1
        nx = []
        for q in fr:
            for o in edges.get(q, ()):
                if o != "CORE" and o not in dh:
                    dh[o] = d
                    nx.append(o)
        fr = nx
    return dc, dh


def building_tiles(S):
    occ = set()
    for i, s in S.items():
        if s[0] == "core":
            for dx in (0, 1):
                for dy in (0, 1):
                    occ.add((s[1] + dx, s[2] + dy))
        elif s[0] != "builder_bot":
            occ.add((s[1], s[2]))
    return occ


def open_tiles(g, S, ours, line_xy=None):
    """spike-able tiles: no building, terrain not wall/void, outside our core 4x4 block, Chebyshev <= 6 from our core,
    within Chebyshev 1 of one of our line tiles (conveyor/splitter/harvester). Also variant: line tile itself within 6."""
    occ = building_tiles(S)
    line = [(s[1], s[2]) for s in S.values() if s[4] == ours and s[0] in LINE]
    ct = core_tiles(g, ours)
    cx, cy = g.core[ours]
    cand, cand_alt = set(), set()
    for (x, y) in line:
        inner = dcore(g, ours, (x, y)) <= 6
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                q = (x + dx, y + dy)
                if q in occ or not (0 <= q[0] < g.W and 0 <= q[1] < g.H) or g.env.get(q, 1) in WALLVOID:
                    continue
                if cx - 1 <= q[0] <= cx + 2 and cy - 1 <= q[1] <= cy + 2:
                    continue
                if dcore(g, ours, q) <= 6:
                    cand.add(q)
                if inner:
                    cand_alt.add(q)
    nonore = sum(1 for q in cand if g.env.get(q) not in (2, 3, 4))
    return len(cand), nonore, len(cand_alt), len(line)


def analyze(g, ours, spike_rows):
    opp = other(ours)
    n = g.n
    ctr_o, ctr_e = ccenter(g, ours), ccenter(g, opp)
    u = (ctr_e[0] - ctr_o[0], ctr_e[1] - ctr_o[1])
    flow_cache, open_cache = {}, {}
    # shots by turn: ours (shooter building in snapshot t-1)
    res = []
    games_open = {}
    for r in (20, 30, 40, 60, 80, 100):
        if r < n:
            games_open[r] = open_tiles(g, g.snaps[r], ours)
    for sr in spike_rows:
        sid, b = sr["sid"], sr["b"]
        sxy = tuple(sr["xy"])
        row = {"gid": sr["gid"], "sid": sid, "b": b, "xy": list(sxy), "d_our_core": sr["d_our_core"],
               "map": sr["map"], "band": sr["band"], "opp": sr["opp"]}
        # --- 1. builder
        bl = [e for e in g.ev[b]["builds"] if (e[1], e[2]) == sxy]
        cand = []
        for (bid, _, _) in bl:
            s = g.snaps[b].get(bid) or g.snaps[max(b - 1, 0)].get(bid)
            if s and s[0] == "builder_bot" and s[4] == opp:
                cand.append(bid)
        how = None
        bid = None
        if len(set(cand)) == 1:
            bid, how = cand[0], "event"
        elif len(set(cand)) > 1:
            bid, how = sorted(set(cand))[0], "event_multi"
        else:
            adj = [i for i, s in g.snaps[b].items() if s[0] == "builder_bot" and s[4] == opp
                   and abs(s[1] - sxy[0]) + abs(s[2] - sxy[1]) == 1]
            if len(adj) == 1:
                bid, how = adj[0], "adjacent"
            elif len(adj) > 1:
                how = "ambiguous"
            else:
                how = "none"
        row["attr"] = how
        row["bid"] = bid
        pos = {}
        birth = None
        if bid is not None:
            birth = g.born[bid][0] if bid in g.born else None
            for t in range(max(0, b - W_PATH), b + 1):
                s = g.snaps[t].get(bid)
                if s:
                    pos[t] = (s[1], s[2])
            row["born"] = birth
            row["born_in_window"] = birth is not None and birth > b - W_PATH
            row["builder_hp_b"] = g.snaps[b][bid][3] if bid in g.snaps[b] else None
        if pos:
            ts = sorted(pos)
            t0 = ts[0]
            row["t0"] = t0
            dcs = {t: dcore(g, ours, pos[t]) for t in ts}
            row["dcore_b"] = dcs[ts[-1]]
            t6 = next((t for t in ts if dcs[t] <= 6), None)
            row["in6_t"] = t6
            row["in6_lead"] = (b - t6) if t6 is not None else None
            row["in6_censored"] = (t6 == t0) if t6 is not None else None
            t3 = next((t for t in ts if cheb(pos[t], sxy) <= 3), None)
            row["in3_t"] = t3
            row["in3_lead"] = (b - t3) if t3 is not None else None
            row["in3_censored"] = (t3 == t0) if t3 is not None else None
            # origin: last position outside Cheb 6 before entry (needs t6 > t0)
            ang = None
            if t6 is not None and t6 > t0:
                prev = max(t for t in ts if t < t6 and dcs[t] > 6) if any(t < t6 and dcs[t] > 6 for t in ts) else None
                if prev is not None:
                    v = (pos[prev][0] - ctr_o[0], pos[prev][1] - ctr_o[1])
                    ang = angle_deg(v, u)
            row["origin_angle"] = None if ang is None else round(ang, 1)
            row["origin"] = side_class(ang)
            v0 = (pos[t0][0] - ctr_o[0], pos[t0][1] - ctr_o[1])
            a0 = angle_deg(v0, u)
            row["start_angle"] = None if a0 is None else round(a0, 1)
            row["start_class"] = side_class(a0)
            row["start_dcore"] = dcs[t0]
            # entry tile angle (first position within 6)
            if t6 is not None:
                ve = (pos[t6][0] - ctr_o[0], pos[t6][1] - ctr_o[1])
                ae = angle_deg(ve, u)
                row["entry_angle"] = None if ae is None else round(ae, 1)
                row["entry_class"] = side_class(ae)
            # --- 2. visibility of the builder, rounds b-30..b
            fs_all = fs_bc = None
            for t in ts:
                if fs_bc is None and seen_by(g.snaps[t], ours, g, pos[t], False):
                    fs_bc = t
                if fs_all is None and seen_by(g.snaps[t], ours, g, pos[t], True):
                    fs_all = t
                if fs_bc is not None and fs_all is not None:
                    break
            row["seen_bc_t"] = fs_bc
            row["seen_all_t"] = fs_all
            row["lead_bc"] = (b - fs_bc) if fs_bc is not None else None
            row["lead_all"] = (b - fs_all) if fs_all is not None else None
            row["seen_censored"] = (fs_all == t0) if fs_all is not None else None
            # --- same quantities over the builder's whole life up to b (window-free; censored only by its birth)
            lt = [t for t in range(0, b + 1) if g.snaps[t].get(bid)]
            lpos = {t: (g.snaps[t][bid][1], g.snaps[t][bid][2]) for t in lt}
            ldc = {t: dcore(g, ours, lpos[t]) for t in lt}
            row["life_t0"] = lt[0]
            l6 = next((t for t in lt if ldc[t] <= 6), None)
            row["life_in6_t"] = l6
            row["life_in6_lead"] = (b - l6) if l6 is not None else None
            l3 = next((t for t in lt if cheb(lpos[t], sxy) <= 3), None)
            row["life_in3_t"] = l3
            row["life_in3_lead"] = (b - l3) if l3 is not None else None
            lang = None
            if l6 is not None and any(t < l6 and ldc[t] > 6 for t in lt):
                pv = max(t for t in lt if t < l6 and ldc[t] > 6)
                lang = angle_deg((lpos[pv][0] - ctr_o[0], lpos[pv][1] - ctr_o[1]), u)
            row["life_origin_angle"] = None if lang is None else round(lang, 1)
            row["life_origin"] = side_class(lang)
            fl = None
            for t in lt:
                if seen_by(g.snaps[t], ours, g, lpos[t], True):
                    fl = t
                    break
            row["life_seen_all_t"] = fl
            row["life_lead_all"] = (b - fl) if fl is not None else None
            # --- 3b. turret range / hits on the builder in [b-10, b]
            rng = {"gunner": 0, "sentinel": 0}
            line_ = {"gunner": 0, "sentinel": 0}
            hits_t = 0
            hp_lost = 0
            hp_lost_ours = 0
            by = {"turret": 0, "builder": 0}
            for t in range(max(0, b - W_PRE), b + 1):
                if t not in pos:
                    continue
                p = pos[t]
                Sp = g.snaps[t]
                for i, s in Sp.items():
                    if s[4] == ours and s[0] in TURRET_R2:
                        d2 = (p[0] - s[1]) ** 2 + (p[1] - s[2]) ** 2
                        if d2 <= TURRET_R2[s[0]]:
                            rng[s[0]] += 1
                            fx, fy = VEC.get(s[5], (0, 0))
                            if (fx, fy) != (0, 0):
                                for k in range(1, 6):
                                    q = (s[1] + k * fx, s[2] + k * fy)
                                    if (q[0] - s[1]) ** 2 + (q[1] - s[2]) ** 2 > TURRET_R2[s[0]]:
                                        break
                                    if q == p:
                                        line_[s[0]] += 1
                                        break
                dl = sum(d for (i, d) in g.ev[t]["hp"] if i == bid and d < 0)
                if dl < 0:
                    hits_t += 1
                    hp_lost += -dl
                    ptiles = {p, pos.get(t - 1, p)}
                    src = None
                    prevS = g.snaps[t - 1] if t > 0 else {}
                    for (fx_, fy_, tx_, ty_) in g.ev[t]["shots"]:
                        if (tx_, ty_) in ptiles:
                            sh = next((s for s in prevS.values() if (s[1], s[2]) == (fx_, fy_) and s[0] in
                                       ("gunner", "sentinel", "spike", "launcher") and s[4] == ours), None)
                            if sh:
                                src = "turret"
                                break
                    if src is None:
                        for (aid, ax, ay) in g.ev[t]["attacks"]:
                            a = prevS.get(aid)
                            if a and a[4] == ours and (ax, ay) in ptiles:
                                src = "builder"
                                break
                    if src:
                        by[src] += 1
                        hp_lost_ours += -dl
            row["rng_gunner"] = rng["gunner"]
            row["rng_sentinel"] = rng["sentinel"]
            row["line_gunner"] = line_["gunner"]
            row["line_sentinel"] = line_["sentinel"]
            row["hit_turns"] = hits_t
            row["hp_lost"] = hp_lost
            row["hp_lost_ours"] = hp_lost_ours
            row["hit_by_turret"] = by["turret"]
            row["hit_by_builder"] = by["builder"]
        # --- 2b. our units near S tile, [b-10, b]
        near_b, near_before, on_tile = 0, 0, 0
        for t in range(max(0, b - W_PRE), b + 1):
            hit = False
            for i, s in g.snaps[t].items():
                if s[4] == ours and s[0] == "builder_bot":
                    d = cheb((s[1], s[2]), sxy)
                    if d <= 1:
                        hit = True
                        if d == 0 and t < b:
                            on_tile += 1
            if hit:
                near_b += 1
                if t < b:
                    near_before += 1
        row["our_unit_cheb1_rounds_b10_b"] = near_b
        row["our_unit_cheb1_rounds_b10_bm1"] = near_before
        row["our_unit_on_tile_rounds"] = on_tile
        # --- 3a. pre-emption feasibility
        feas, feas_nb, empty_k, adj_k, bot_k = [], [], [], [], []
        for k in range(1, W_PRE + 1):
            t = b - k
            if t < 0:
                break
            S = g.snaps[t]
            occ = building_tiles(S)
            wall = g.env.get(sxy, 1) in WALLVOID
            empty = (sxy not in occ) and not wall
            bot = any(s[0] == "builder_bot" and (s[1], s[2]) == sxy for s in S.values())
            adj = any(s[0] == "builder_bot" and s[4] == ours and abs(s[1] - sxy[0]) + abs(s[2] - sxy[1]) == 1
                      for s in S.values())
            if empty:
                empty_k.append(k)
            if adj:
                adj_k.append(k)
            if bot:
                bot_k.append(k)
            if empty and adj:
                feas.append(k)
                if not bot:
                    feas_nb.append(k)
        row["empty_k"] = empty_k
        row["adj_k"] = adj_k
        row["bot_on_tile_k"] = bot_k
        row["feas_k"] = feas
        row["feas_nobot_k"] = feas_nb
        # --- 4. position along the line, open tiles at b-1
        t = b - 1 if b >= 1 else 0
        if t not in flow_cache:
            flow_cache[t] = flow(g.snaps[t], ours)
            open_cache[t] = open_tiles(g, g.snaps[t], ours)
        dc, dh = flow_cache[t]
        beside = []
        Sb, Sbm = g.snaps[b], g.snaps[t]
        for i, s in Sbm.items():
            if s[4] == ours and s[0] in LINE and i in Sb and cheb((s[1], s[2]), sxy) == 1:
                beside.append((s[0], (s[1], s[2])))
        convs = [(dc.get(q), dh.get(q), q) for (k, q) in beside if k in CHAIN]
        row["n_beside_conv"] = len(convs)
        row["n_beside_harv"] = sum(1 for (k, q) in beside if k == "harvester")
        def cls(c, h):
            if c is None:
                return "no_core_path"
            if c <= 3:
                return "core3"
            if h is not None and h <= 3:
                return "harv3"
            return "middle"
        if convs:
            withc = [x for x in convs if x[0] is not None]
            pick = min(withc, key=lambda x: x[0]) if withc else convs[0]
            row["pos_class"] = cls(pick[0], pick[1])
            row["pos_dc"], row["pos_dh"] = pick[0], pick[1]
            row["pos_classes_any"] = sorted({cls(c, h) for (c, h, q) in convs})
            row["pos_both_ends"] = bool(pick[0] is not None and pick[0] <= 3 and pick[1] is not None and pick[1] <= 3)
        else:
            row["pos_class"] = "harvester_only"
        if row["n_beside_harv"]:
            row["pos_classes_any"] = sorted(set(row.get("pos_classes_any", [])) | {"harvester"})
        no, nn, na, nl = open_cache[t]
        row["n_open"], row["n_open_nonore"], row["n_open_alt"], row["n_line"] = no, nn, na, nl
        res.append(row)
    return res, games_open
