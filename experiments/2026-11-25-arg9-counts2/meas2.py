"""Counts #7 (enemy spikes relative to our chains) and #8 (B1 baseline: spikes beside H1 and beside H1's first conveyor).
Reuses ../2026-11-25-arg9-counts/{common,meas}.py and ../2026-11-25-arg8-cf/scene.py unchanged.
Round convention (as meas.py): snapshot r = state after turn r; entity born turn b stands in snapshots b..d-1 (d = death turn)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
OLD = os.path.join(HERE, "..", "2026-11-25-arg9-counts")
sys.path.insert(0, OLD)
import common  # noqa: E402,F401
import meas  # noqa: E402
import scene  # noqa: E402
from scene import cheb, VEC  # noqa: E402

NB8 = meas.NB8
CHAIN = ("conveyor", "splitter")
CARD = ((0, -1), (1, 0), (0, 1), (-1, 0))
WALLVOID = (1, 5)


def other(t):
    return "B" if t == "A" else "A"


def core_tiles(g, t):
    c = g.core[t]
    return [(c[0] + dx, c[1] + dy) for dx in (0, 1) for dy in (0, 1)]


def dcore(g, t, xy):
    return min(cheb(xy, q) for q in core_tiles(g, t))


def first_tile_walk(g, r, hxy, team):
    """same walk as scene.chain_connected, but also returns the first belt tile (adjacent to the harvester) of the
    shortest found path. Returns (connected, length, first_tile or None)."""
    S = scene.at(g, r)
    bt = {}
    for i, s in S.items():
        if s[0] in ("conveyor", "splitter", "core") and s[4] == team:
            if s[0] == "core":
                for dx in (0, 1):
                    for dy in (0, 1):
                        bt[(s[1] + dx, s[2] + dy)] = s
            else:
                bt[(s[1], s[2])] = s
    seen = set()
    fr = []
    for dx, dy in CARD:
        q = (hxy[0] + dx, hxy[1] + dy)
        s = bt.get(q)
        if s is None:
            continue
        if s[0] == "core":
            return True, 0, None
        if s[5] in VEC:
            fx, fy = VEC[s[5]]
            if s[0] == "conveyor" and (q[0] + fx, q[1] + fy) == hxy:
                continue
            if s[0] == "splitter" and (q[0] - fx, q[1] - fy) != hxy:
                continue
        seen.add(q)
        fr.append((q, q))
    n = 0
    while fr:
        n += 1
        nx = []
        for (q, first) in fr:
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
                    return True, n, first
                if t[0] == "splitter":
                    gx, gy = VEC.get(t[5], (0, 0))
                    if (o[0] - gx, o[1] - gy) != q:
                        continue
                elif t[0] == "conveyor":
                    gx, gy = VEC.get(t[5], (0, 0))
                    if (o[0] + gx, o[1] + gy) == q:
                        continue
                seen.add(o)
                nx.append((o, first))
        fr = nx
    return False, None, None


def analyze(G, ours):
    g = G
    opp = other(ours)
    n = g.n
    dth = g.died.get
    spikes = []          # enemy spikes: dict
    by_tile = {}         # tile -> list of enemy spike dicts
    mine = []
    for i, b in g.born.items():
        r, kind, x, y, t = b
        if kind == "spike" and t == opp:
            sp = {"id": i, "xy": (x, y), "b": r, "d": dth(i)}
            spikes.append(sp)
            by_tile.setdefault((x, y), []).append(sp)
        elif t == ours and kind in CHAIN + ("harvester",):
            mine.append({"id": i, "kind": kind, "xy": (x, y), "b": r, "d": dth(i)})
    all_spikes_any = {}  # tile -> [(id, team, b, d)] for shot attribution (both teams)
    for i, b in g.born.items():
        if b[1] == "spike":
            all_spikes_any.setdefault((b[2], b[3]), []).append((i, b[4], b[0], dth(i)))
    vt = meas.vis_table(g, ours)
    ecore = g.core[opp]
    res = {"n": n}

    def hi_of(m):
        return (m["d"] - 1) if m["d"] is not None else n - 1

    def hi_s(sp):
        return (sp["d"] - 1) if sp["d"] is not None else n - 1

    def first_seen_between(xy, t0, t1):
        for t in range(max(t0, 0), min(t1, n - 1) + 1):
            if meas.seen(vt, t, xy):
                return t
        return None

    # ------------- #7 rows per enemy spike
    rows = []
    for sp in spikes:
        x, y = sp["xy"]
        b = sp["b"]
        near = {"harvester": [], "conveyor": []}
        for m in mine:
            if m["kind"] == "splitter":
                key = "conveyor"
            else:
                key = m["kind"]
            if cheb(m["xy"], sp["xy"]) != 1:
                continue
            lo = max(m["b"], b)
            hi = min(hi_of(m), hi_s(sp))
            if lo <= hi:
                near[key].append(dict(m, lo=lo))
        row = {"sid": sp["id"], "xy": [x, y], "b": b, "d": sp["d"],
               "d_our_core": dcore(g, ours, sp["xy"]), "d_enemy_core": dcore(g, opp, sp["xy"])}
        for key in ("harvester", "conveyor"):
            L = near[key]
            at_b = [m for m in L if m["b"] <= b]      # standing in snapshot b (placed turn <= b)
            bef = [m for m in at_b if m["b"] < b]
            same = [m for m in at_b if m["b"] == b]
            aft = sorted((m for m in L if m["b"] > b), key=lambda m: (m["b"], m["id"]))
            row["%s_at_b" % key] = bool(at_b)
            rel = "before" if bef else ("same" if same else ("after" if aft else "none"))
            row["%s_rel" % key] = rel
            row["%s_n" % key] = len(L)
            if aft:
                cb = aft[0]["b"]
                fs = first_seen_between(sp["xy"], b, cb - 1)
                row["%s_after_cb" % key] = cb
                row["%s_after_seen" % key] = fs is not None
                row["%s_after_first_seen" % key] = fs
        h, c = row["harvester_at_b"], row["conveyor_at_b"]
        row["beside_class"] = "both" if (h and c) else ("harvester" if h else ("conveyor_only" if c else "neither"))
        rows.append(row)
    res["spikes"] = rows

    # ------------- our conveyors that died to a spike
    hpd = [dict() for _ in range(n)]
    for r in range(n):
        for (i, d) in g.ev[r]["hp"]:
            hpd[r][i] = hpd[r].get(i, 0) + d
    kills = []
    for m in mine:
        if m["kind"] not in CHAIN or m["d"] is None:
            continue
        bd = m["d"]
        if hpd[bd].get(m["id"], 0) >= 0:
            continue
        shooters = []
        for (fx, fy, tx, ty) in g.ev[bd]["shots"]:
            if (tx, ty) != m["xy"]:
                continue
            for (sid, st, sb, sd) in all_spikes_any.get((fx, fy), ()):
                if st == opp and sb <= bd - 1 and (sd is None or sd > bd - 1):
                    shooters.append((sid, sb))
        if not shooters:
            continue
        att = any((a[1], a[2]) == m["xy"] for a in g.ev[bd]["attacks"])
        rels = set()
        seens = []
        for (sid, sb) in set(shooters):
            rels.add("spike_before_conv" if sb < m["b"] else ("same_turn" if sb == m["b"] else "spike_after_conv"))
            if sb < m["b"]:
                sxy = next(s["xy"] for s in spikes if s["id"] == sid)
                seens.append(first_seen_between(sxy, sb, m["b"] - 1) is not None)
        kills.append({"cid": m["id"], "xy": list(m["xy"]), "cb": m["b"], "cd": bd, "n_shooters": len(set(shooters)),
                      "rel": "|".join(sorted(rels)), "builder_also": att, "seen_before_placed": (any(seens) if seens else None)})
    res["kills"] = kills

    # ------------- #8
    harv = [m for m in mine if m["kind"] == "harvester"]
    ti_h = [m for m in harv if g.env.get(m["xy"]) == 2]
    if not ti_h:
        res["h1"] = None
        return res
    H = sorted(ti_h, key=lambda m: (m["b"], m["id"]))[0]
    hxy = H["xy"]
    h1 = {"hid": H["id"], "xy": list(hxy), "birth": H["b"], "death": H["d"], "n_ti_harv": len(ti_h)}
    hh = hi_of(H)
    # first enemy spike within Chebyshev 1 of H1 (count 5)
    fb = None
    for dx, dy in NB8:
        for sp in by_tile.get((hxy[0] + dx, hxy[1] + dy), ()):
            lo = max(H["b"], sp["b"])
            hi = min(hh, hi_s(sp))
            if lo <= hi and (fb is None or lo < fb):
                fb = lo
    h1["first_beside_h1"] = fb
    # change turns (as meas.py)
    chg = set()
    for r in range(n):
        ev = g.ev[r]
        if any(p[4] == ours and p[1] in CHAIN + ("harvester", "core") for p in ev["placed"]) or \
           any(st[4] == ours and st[0] in CHAIN + ("harvester", "core") for (_, st) in ev["removed"]):
            chg.add(r)
    chg.add(H["b"])
    chg = sorted(k for k in chg if H["b"] <= k <= hh)
    series = []      # (turn, connected, first_tile)
    mism = 0
    for k in chg:
        c, ln, ft = first_tile_walk(g, k, hxy, ours)
        if c != scene.chain_connected(g, k, hxy, ours)[0]:
            mism += 1
        series.append((k, c, ft))
    h1["walk_mismatch"] = mism
    tc = next((k for (k, c, ft) in series if c), None)
    h1["first_connected"] = tc
    tile1 = None
    h1["first_conv_tile"] = None
    h1["adj_core_direct"] = False
    if tc is not None:
        ft = next(ft for (k, c, ft) in series if k == tc)
        if ft is None:
            h1["adj_core_direct"] = True
        else:
            tile1 = ft
            h1["first_conv_tile"] = list(ft)
    conv_by_tile = {}
    for m in mine:
        if m["kind"] in CHAIN:
            conv_by_tile.setdefault(m["xy"], []).append(m)
    # fixed tile: spikes within Cheb 1 of tile1, not within Cheb 1 of H1
    fc = None
    fc_pre = None
    if tile1 is not None:
        for dx, dy in NB8:
            q = (tile1[0] + dx, tile1[1] + dy)
            if cheb(q, hxy) <= 1:
                continue
            for sp in by_tile.get(q, ()):
                for cm in conv_by_tile.get(tile1, ()):
                    lo = max(cm["b"], sp["b"], H["b"])
                    hi = min(hi_of(cm), hi_s(sp), hh)
                    if lo <= hi and (fc is None or lo < fc):
                        fc, fc_pre = lo, ("spike_first" if sp["b"] < cm["b"] else ("same_turn" if sp["b"] == cm["b"] else "conv_first"))
    h1["first_beside_conv1_fixed"] = fc
    h1["conv1_fixed_order"] = fc_pre
    # dynamic: first tile recomputed at every change turn while connected
    fd = None
    tiles_dyn = []
    for idx, (k, c, ft) in enumerate(series):
        if not c or ft is None:
            continue
        nxt = series[idx + 1][0] - 1 if idx + 1 < len(series) else hh
        tiles_dyn.append(list(ft))
        for dx, dy in NB8:
            q = (ft[0] + dx, ft[1] + dy)
            if cheb(q, hxy) <= 1:
                continue
            for sp in by_tile.get(q, ()):
                lo = max(k, sp["b"])
                hi = min(nxt, hi_s(sp), hh)
                if lo <= hi and (fd is None or lo < fd):
                    fd = lo
    h1["first_beside_conv1_dynamic"] = fd
    h1["n_distinct_first_tiles"] = len({tuple(t) for t in tiles_dyn})
    # first enemy spike anywhere (any distance) for context
    h1["first_enemy_spike_any"] = min((sp["b"] for sp in spikes), default=None)
    # buildable tiles at Chebyshev 2 from H1 adjacent to conv1 (R-SPK-02: not on our core's 4x4 block)
    if tile1 is not None:
        cx, cy = g.core[ours]
        T = []
        for x in range(hxy[0] - 2, hxy[0] + 3):
            for y in range(hxy[1] - 2, hxy[1] + 3):
                q = (x, y)
                if cheb(q, hxy) != 2 or cheb(q, tile1) != 1:
                    continue
                if not (0 <= x < g.W and 0 <= y < g.H):
                    continue
                T.append(q)
        occ_tc = {(s[1], s[2]) for i, s in scene.at(g, tc).items() if s[0] not in ("builder_bot",)}
        r20 = min(20, n - 1)
        occ20 = {(s[1], s[2]) for i, s in scene.at(g, r20).items() if s[0] not in ("builder_bot",)}
        for s in scene.at(g, tc).values():   # cores cover 2x2
            if s[0] == "core":
                for dx in (0, 1):
                    for dy in (0, 1):
                        occ_tc.add((s[1] + dx, s[2] + dy))
        for s in scene.at(g, r20).values():
            if s[0] == "core":
                for dx in (0, 1):
                    for dy in (0, 1):
                        occ20.add((s[1] + dx, s[2] + dy))
        info = []
        for q in T:
            wall = g.env.get(q, 1) in WALLVOID
            inblk = (cx - 1 <= q[0] <= cx + 2) and (cy - 1 <= q[1] <= cy + 2)
            info.append({"xy": list(q), "env": g.env.get(q), "wall_void": wall, "our_core_block": inblk,
                         "buildable_R_SPK_02": (not wall) and (not inblk),
                         "occupied_tc": q in occ_tc, "occupied_r20": q in occ20})
        h1["t2_tiles"] = info
    res["h1"] = h1
    return res
