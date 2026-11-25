"""Counts #9 (response timeline to enemy spikes that came to our line, plus the mirror: our spikes/sentinels/gunners
beside their chains). Reuses ../2026-11-25-arg9-counts/{common,meas}.py, ../2026-11-25-arg8-cf/scene.py unchanged.
Round convention: snapshot r = state after turn r; an entity born turn b stands in snapshots b..d-1 (d = death turn).
Costs are BASE costs (attack 2, heal 1, gunner 20, sentinel 30; docs/florent-docs.md:1016,1028,1370); cost scale is not in the replay."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
OLD = os.path.join(HERE, "..", "2026-11-25-arg9-counts")
sys.path.insert(0, OLD)
import common  # noqa: E402,F401
import scene  # noqa: E402
from scene import cheb  # noqa: E402

CHAIN = ("conveyor", "splitter")
LINE = CHAIN + ("harvester",)
TURRET = ("gunner", "sentinel", "spike", "launcher")
COST = {"attack": 2, "heal": 1, "gunner": 20, "sentinel": 30}


def other(t):
    return "B" if t == "A" else "A"


def d2(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


def dcore(g, t, xy):
    c = g.core[t]
    return min(cheb(xy, (c[0] + dx, c[1] + dy)) for dx in (0, 1) for dy in (0, 1))


def analyze(g, ours, do_reconnect_for="part1"):
    n = g.n
    opp = other(ours)
    dth = g.died.get
    # ---- per-game indexes
    turret_by_tile = {}
    for i, b in g.born.items():
        if b[1] in TURRET:
            turret_by_tile.setdefault((b[2], b[3]), []).append((i, b[1], b[4], b[0], dth(i)))
    shots_on = {}                # target tile -> list of (r, kind, team)
    for r in range(n):
        for (fx, fy, tx, ty) in g.ev[r]["shots"]:
            for (i, kd, tm, sb, sd) in turret_by_tile.get((fx, fy), ()):
                if sb <= r - 1 and (sd is None or sd > r - 1):
                    shots_on.setdefault((tx, ty), []).append((r, kd, tm))
    atk_on = {}                  # tile -> list of (r, team)
    for r in range(n):
        for (bid, tx, ty) in g.ev[r]["attacks"]:
            atk_on.setdefault((tx, ty), []).append((r, g.born[bid][4] if bid in g.born else None))
    heals = [[] for _ in range(n)]
    for r in range(n):
        for (bid, tx, ty) in g.ev[r]["heals"]:
            heals[r].append((g.born[bid][4] if bid in g.born else None, tx, ty))
    hpd = [dict() for _ in range(n)]
    for r in range(n):
        for (i, d) in g.ev[r]["hp"]:
            hpd[r][i] = hpd[r].get(i, 0) + d
    bpos = {ours: [], opp: []}
    for r in range(n):
        L = {ours: [], opp: []}
        for i, s in g.snaps[r].items():
            if s[0] == "builder_bot":
                L[s[4]].append((s[1], s[2]))
        for t in (ours, opp):
            bpos[t].append(L[t])
    # placed events of turrets by team: (r, kind, xy)
    placed_t = {ours: [], opp: []}
    for r in range(n):
        for (i, kind, x, y, t) in g.ev[r]["placed"]:
            if kind in ("gunner", "sentinel", "spike"):
                placed_t[t].append((r, kind, (x, y)))
    line = {ours: [], opp: []}
    for i, b in g.born.items():
        if b[1] in LINE:
            line[b[4]].append({"id": i, "kind": b[1], "xy": (b[2], b[3]), "b": b[0], "d": dth(i)})
    chg_cache = {}
    conn_cache = {}

    def chg_turns(team):
        if team not in chg_cache:
            c = set()
            for r in range(n):
                ev = g.ev[r]
                if any(p[4] == team and p[1] in LINE + ("core",) for p in ev["placed"]) or \
                   any(st[4] == team and st[0] in LINE + ("core",) for (_, st) in ev["removed"]):
                    c.add(r)
            chg_cache[team] = sorted(c)
        return chg_cache[team]

    def conn(r, h, team):
        k = (r, h["id"])
        if k not in conn_cache:
            conn_cache[k] = scene.chain_connected(g, r, h["xy"], team)[0]
        return conn_cache[k]

    rows = []
    for tid, bb in g.born.items():
        kind = bb[1]
        X = bb[4]
        if kind not in ("spike", "sentinel", "gunner"):
            continue
        part = "part1" if X == opp else ("part4" if X == ours else None)
        if part is None:
            continue
        if part == "part1" and kind != "spike":
            continue
        Y = other(X)
        b = bb[0]
        xy = (bb[2], bb[3])
        d = dth(tid)
        end = (d if d is not None else n - 1)       # last round counted for the response window
        hi_alive = (d - 1) if d is not None else n - 1
        adj = [m for m in line[Y] if cheb(m["xy"], xy) == 1 and m["b"] < b and (m["d"] is None or m["d"] > b)]
        if not adj or hi_alive < b:
            continue
        row = {"part": part, "kind": kind, "tid": tid, "xy": list(xy), "X": X, "b": b, "d": d, "n": n,
               "d_Y_core": dcore(g, Y, xy), "d_X_core": dcore(g, X, xy), "n_adj": len(adj),
               "adj_kinds": sorted({m["kind"] for m in adj})}
        # arrival of a Y builder within Chebyshev 2 (snapshot r in b..hi_alive)
        arr = None
        for r in range(b, hi_alive + 1):
            if any(cheb(p, xy) <= 2 for p in bpos[Y][r]):
                arr = r
                break
        row["arrive"] = arr
        # first Y builder attack on the tile (turn r >= b, T alive: r <= end)
        fa = None
        na = 0
        for (r, tm) in atk_on.get(xy, ()):
            if tm == Y and b <= r <= end:
                na += 1
                if fa is None or r < fa:
                    fa = r
        row["first_attack"] = fa
        row["n_attacks"] = na
        # first Y gunner/sentinel hit
        fg = fs = None
        ng = ns = 0
        for (r, kd, tm) in shots_on.get(xy, ()):
            if tm == Y and b <= r <= end:
                if kd == "gunner":
                    ng += 1
                    fg = r if fg is None or r < fg else fg
                elif kd == "sentinel":
                    ns += 1
                    fs = r if fs is None or r < fs else fs
        row["first_gunner_hit"], row["first_sentinel_hit"] = fg, fs
        row["n_gunner_hits"], row["n_sentinel_hits"] = ng, ns
        row["first_turret_hit"] = min([x for x in (fg, fs) if x is not None], default=None)
        # death and cause
        cause = "survived"
        if d is not None:
            src = set()
            if any(tm == Y and r == d for (r, tm) in atk_on.get(xy, ())):
                src.add("builder")
            for (r, kd, tm) in shots_on.get(xy, ()):
                if r == d and tm == Y:
                    src.add(kd)
            dmg = hpd[d].get(tid, 0) < 0
            if src and dmg:
                cause = "+".join(sorted(src))
            elif dmg:
                cause = "damage_unattributed"
            else:
                cause = "removed_no_damage"
        row["cause"] = cause
        # first adjacent building death (adjacent buildings standing at b)
        dd_any = dd_dmg = None
        for m in adj:
            if m["d"] is None:
                continue
            if dd_any is None or m["d"] < dd_any:
                dd_any = m["d"]
            if hpd[m["d"]].get(m["id"], 0) < 0 and (dd_dmg is None or m["d"] < dd_dmg):
                dd_dmg = m["d"]
        row["adj_death_any"], row["adj_death_dmg"] = dd_any, dd_dmg
        # Ti spent by Y near T during (b, end]
        heal_n = 0
        for r in range(b + 1, end + 1):
            for (tm, tx, ty) in heals[r]:
                if tm == Y and cheb((tx, ty), xy) <= 1:
                    heal_n += 1
        g_n = s_n = 0
        fgb = fsb = fspb = None
        sp_n = 0
        for (r, kd, q) in placed_t[Y]:
            if b < r <= end:
                if kd == "gunner" and d2(q, xy) <= 13:
                    g_n += 1
                    fgb = r if fgb is None else min(fgb, r)
                elif kd == "sentinel" and d2(q, xy) <= 32:
                    s_n += 1
                    fsb = r if fsb is None else min(fsb, r)
                elif kd == "spike" and cheb(q, xy) <= 1:
                    sp_n += 1
                    fspb = r if fspb is None else min(fspb, r)
        row["first_gunner_build"], row["first_sentinel_build"], row["first_spike_build"], row["spike_builds"] = fgb, fsb, fspb, sp_n
        row["first_spike_hit"] = min([r for (r, kd, tm) in shots_on.get(xy, ()) if tm == Y and kd == "spike" and b <= r <= end], default=None)
        # our adjacent chain/harvester buildings (standing at b) that died by damage while T stood (turn <= end)
        row["n_adj_dmg_dead_alive"] = sum(1 for m in adj if m["d"] is not None and m["d"] <= end and hpd[m["d"]].get(m["id"], 0) < 0)
        row["n_adj_dmg_dead_all"] = sum(1 for m in adj if m["d"] is not None and hpd[m["d"]].get(m["id"], 0) < 0)
        att_n = sum(1 for (r, tm) in atk_on.get(xy, ()) if tm == Y and b < r <= end)
        row.update({"heals": heal_n, "gunner_builds": g_n, "sentinel_builds": s_n, "attacks_b1": att_n,
                    "ti_with_spikes": att_n * COST["attack"] + heal_n * COST["heal"] + g_n * COST["gunner"] + s_n * COST["sentinel"] + sp_n * 20, "ti": att_n * COST["attack"] + heal_n * COST["heal"] + g_n * COST["gunner"] + s_n * COST["sentinel"]})
        # reconnection (part1 only)
        if part == "part1":
            rec = {"status": "no_dmg_death", "delay": None, "n_cut": 0}
            if dd_dmg is not None:
                k = dd_dmg
                cut = []
                for h in line[Y]:
                    if h["kind"] != "harvester" or h["b"] > k - 1 or (h["d"] is not None and h["d"] <= k):
                        continue
                    if conn(k - 1, h, Y) and not conn(k, h, Y):
                        cut.append(h)
                rec["n_cut"] = len(cut)
                if not cut:
                    rec["status"] = "no_cut"
                else:
                    best = None
                    for h in cut:
                        lim = h["d"] if h["d"] is not None else n
                        for t in chg_turns(Y):
                            if t <= k or t >= lim:
                                continue
                            if conn(t, h, Y):
                                if best is None or t < best:
                                    best = t
                                break
                    if best is None:
                        rec["status"] = "not_reconnected"
                    else:
                        rec["status"] = "reconnected"
                        rec["delay"] = best - k
                        rec["round"] = best
            row["rec"] = rec
            row["rel_h"] = any(m["kind"] == "harvester" for m in adj)
        rows.append(row)
    return rows
