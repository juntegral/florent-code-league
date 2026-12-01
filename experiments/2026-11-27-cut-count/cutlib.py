"""cutlib: chain-cut analysis of ONE replay for ONE defending side S (stage 2 count, no verdict).

Definitions (docs in README.md of this folder):
  * Ti harvester = a harvester of S standing on a Ti ore tile (graphfeat ORE_TI '2').
  * connected(r) = the harvester tile is in the core reach of graphfeat.flow_graph(state after turn r, S) (same truth as m1p_count.reach_series).
  * cut event = connected(r-1) and not connected(r) while the same harvester stands at r. The path P at r-1 = tiles forward-reachable from the
    harvester along flow-graph edges that are also in the core reach (every route harvester -> core). The removed buildings of the cut = tiles of P whose
    building id at r-1 is gone (or replaced by another id) in the state at r; rotated = same id, other direction.
    primary = among the removed tiles the ones whose removal alone disconnects the harvester (bridges; if none, all removed), the one nearest the harvester
    along the flow graph.
  * cause of a removed building = losstag rule as in experiments/2026-11-26-arg11-count/spike_count.py Game.cause (mine, pit, self_removed (no damage in r or
    r-1), spike (damaged, enemy spike within Chebyshev 1 fired in r or r-1), turret (enemy gunner/sentinel fired at its tile), builder (enemy builder attacked its
    tile), other).
Only reads: decode.decode(path, True) and graphfeat.iter_states(path). The caller must have asserted map/holdout before calling analyze()."""
import bisect
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import graphfeat as G  # noqa: E402

VIS = {"builder_bot": 20, "gunner": 13, "sentinel": 32, "launcher": 26, "spike": 8}
CORE_VIS = 36
TURRET_FIRE = ("gunner", "sentinel")
BELTS = ("conveyor", "splitter")
N8 = G.N8
N4 = G.N4
CORE = G.CORE


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def other(t):
    return "B" if t == "A" else "A"


class Ctx:
    def __init__(self, path):
        D = decode.decode(path, True)
        self.D = D
        h = D["header"]
        self.W, self.H, self.rows = h["width"], h["height"], h["rows"]
        self.N = len(D["rounds"])
        self.life = D["lifetimes"]
        self.byid = {l["id"]: l for l in self.life}
        self.core = {"A": set(), "B": set()}
        for l in self.life:
            if l["kind"] == "core":
                for dx in (0, 1):
                    for dy in (0, 1):
                        self.core[l["team"]].add((l["x"] + dx, l["y"] + dy))
        self.block = {t: set((x + dx, y + dy) for (x, y) in self.core[t] for dx in (-1, 0, 1) for dy in (-1, 0, 1)) for t in "AB"}
        self.bots = {t: [l for l in self.life if l["kind"] == "builder_bot" and l["team"] == t] for t in "AB"}
        self.turrets = {t: [l for l in self.life if l["team"] == t and l["kind"] in VIS and l["kind"] != "builder_bot"] for t in "AB"}
        self.bpos = {}
        end_r = self.N - 1
        for l in self.bots["A"] + self.bots["B"]:
            end = min(end_r, (l["died"] - 1) if l["died"] is not None else end_r)
            pos, cur, path, k = {}, (l["x"], l["y"]), l.get("path", []), 0
            for r in range(l["born"], end + 1):
                while k < len(path) and path[k][0] <= r:
                    cur = (path[k][1], path[k][2])
                    k += 1
                pos[r] = cur
            self.bpos[l["id"]] = pos
        self.fires, self.attacks, self.dmg, self.build_at = {}, {}, set(), {}
        self.mine_v, self.pit = {}, set()
        for e in D["events"]:
            k = e[1]
            if k == "fire" and e[2]:
                self.fires.setdefault(e[0], []).append((e[2], e[3], e[4], e[5], e[6], e[7]))
            elif k == "attack":
                self.attacks.setdefault(e[0], []).append((e[3], e[6], e[7], e[2]))
            elif k == "damage":
                self.dmg.add((e[0], e[2]))
            elif k == "mine":
                self.mine_v[e[3]] = e[0]
            elif k == "pit_fall":
                self.pit.add(e[2])
            elif k == "build_action":
                self.build_at.setdefault((e[0], e[6], e[7]), []).append((e[2], e[3], e[4], e[5]))
        # fires at a tile: (r, x, y) -> [(team, kind, fx, fy)]
        self.fire_at = {}
        for r, fl in self.fires.items():
            for (ft, fk, fx, fy, tx, ty) in fl:
                self.fire_at.setdefault((tx, ty), []).append((r, ft, fk, fx, fy))
        self.spikes = {t: [l for l in self.life if l["team"] == t and l["kind"] == "spike"] for t in "AB"}

    def env(self, p):
        x, y = p
        if not (0 <= x < self.W and 0 <= y < self.H):
            return None
        rw = self.rows[y] if y < len(self.rows) else ""
        return rw[x] if x < len(rw) else "0"

    @staticmethod
    def alive(l, r):
        return l["born"] <= r and (l["died"] is None or l["died"] > r)

    def cause(self, r, i, team, x, y):
        mr = self.mine_v.get(i)
        if mr is not None and r - 1 <= mr <= r:
            return "mine"
        if i in self.pit:
            return "pit"
        hit = [rr for rr in (r, r - 1) if (rr, i) in self.dmg]
        if not hit:
            return "self_removed"
        for rr in hit:
            for (ft, fk, fx, fy, tx, ty) in self.fires.get(rr, []):
                if ft != team and fk == "spike" and abs(fx - x) <= 1 and abs(fy - y) <= 1:
                    return "spike"
        for rr in hit:
            for (ft, fk, fx, fy, tx, ty) in self.fires.get(rr, []):
                if ft != team and fk in TURRET_FIRE and (tx, ty) == (x, y):
                    return "turret"
        for rr in hit:
            for (at, tx, ty, _) in self.attacks.get(rr, []):
                if at != team and (tx, ty) == (x, y):
                    return "builder"
        return "other"

    def visible(self, T, p, r, bots_only=False):
        if not bots_only:
            for q in self.core[T]:
                if (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2 <= CORE_VIS:
                    return True
        for l in self.bots[T]:
            if not self.alive(l, r):
                continue
            q = self.bpos[l["id"]].get(r)
            if q and (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2 <= VIS["builder_bot"]:
                return True
        if not bots_only:
            for l in self.turrets[T]:
                if self.alive(l, r) and (l["x"] - p[0]) ** 2 + (l["y"] - p[1]) ** 2 <= VIS[l["kind"]]:
                    return True
        return False


def path_info(g, reach, p):
    """BFS forward from harvester tile p along flow-graph edges. Returns (P = forward set & core reach, dist from p, dist to CORE or None)."""
    dist = {p: 0}
    dq = deque([p])
    dcore = None
    while dq:
        u = dq.popleft()
        for q in g["edges"].get(u, ()):
            if q == CORE:
                if dcore is None:
                    dcore = dist[u] + 1
                continue
            if q not in dist:
                dist[q] = dist[u] + 1
                dq.append(q)
    P = set(t for t in dist if t in reach)
    return P, dist, dcore


def term_class(ctx, st, S, t):
    """What the tile in front of dead-end belt/harvester t holds (for a belt t with a direction)."""
    b = st.bld.get(t)
    if b is None:
        return "?"
    d = b["dir"]
    if d not in G.DVEC:
        return "diag_belt"
    vx, vy = G.DVEC[d]
    q = (t[0] + vx, t[1] + vy)
    e = ctx.env(q)
    if e is None:
        return "edge"
    if e == G.WALL:
        return "wall"
    if e == G.VOID:
        return "void"
    nb = st.bld.get(q)
    if nb is None:
        return "empty"
    own = "own" if nb["team"] == S else "enemy"
    if nb["kind"] in BELTS:
        return own + "_belt_refuses"
    return own + ":" + nb["kind"]


def analyze(path, S):
    ctx = Ctx(path)
    E = other(S)
    core = ctx.core[S]
    block = ctx.block[S]

    def core_d(p):
        return min(cheb(p, q) for q in core)

    harv = {}
    spikes_out = {}
    chain_hist = []   # (r, chainset, occset) when changed
    prev = None
    last = None
    births = {}
    for l in ctx.spikes[E]:
        births.setdefault(l["born"], []).append(l)
    seen_ids = set()

    def finalize(rec, st, g, reach, r_last):
        """harvester record finished at r_last (last round it stood)."""
        rec["r_last"] = r_last
        rec["end"] = ("died" if rec["died"] is not None else "game_end")
        rec["end_state"] = rec["state"]
        if rec["died"] is not None:
            l = ctx.byid[rec["id"]]
            rec["death_cause"] = ctx.cause(rec["died"], rec["id"], S, l["x"], l["y"])
            if rec["death_cause"] == "spike":
                best = None
                for (fr, ft, fk, fx, fy) in ctx.fire_at.get((l["x"], l["y"]), ()):
                    if ft == E and fk == "spike" and l["born"] <= fr <= rec["died"]:
                        for sp in ctx.spikes[E]:
                            if (sp["x"], sp["y"]) == (fx, fy) and sp["born"] <= fr and (sp["died"] is None or sp["died"] >= fr):
                                if best is None or sp["born"] < best["born"]:
                                    best = sp
                rec["dspike_born"] = best["born"] if best else None
        if rec["first_conn"] is None:
            rec["never"] = never_analysis(rec, st, g, reach, r_last)

    def never_analysis(rec, st, g, reach, r_last):
        p = (rec["x"], rec["y"])
        P, dist, dcore = path_info(g, reach, p)
        F = [t for t in dist if t != p]
        out = {"n_fwd": len(F), "age": r_last - rec["born"] + 1}
        # terminus: forward nodes with no out edge (dead ends), farthest from p
        term = [t for t in F if not g["edges"].get(t)]
        if not F:
            out["label"] = "no_chain_started"
            out["term"] = None
        elif not term:
            out["label"] = "chain_loops_or_leaks"
            out["term"] = None
        else:
            t = max(term, key=lambda x: dist[x])
            out["term"] = term_class(ctx, st, S, t)
            out["term_dist_core"] = core_d(t)
            tc = out["term"]
            out["label"] = ("chain_unfinished_dead_end_empty" if tc == "empty" else
                            "blocked_" + tc.replace(":", "_"))
        # enemy-caused belt losses near the harvester during its life
        n_en = 0
        for l in ctx.life:
            if l["team"] == S and l["kind"] in BELTS and l["died"] is not None and rec["born"] <= l["died"] <= r_last + 1 and cheb((l["x"], l["y"]), p) <= 3:
                c = ctx.cause(l["died"], l["id"], S, l["x"], l["y"])
                if c in ("spike", "turret", "builder"):
                    n_en += 1
        out["enemy_belt_losses_near"] = n_en
        # who built it
        bb = [b for b in ctx.build_at.get((rec["born"], p[0], p[1]), []) if b[1] == S]
        out["builder"] = bb[0][0] if bb else None
        if bb:
            bl = ctx.byid.get(bb[0][0])
            bid = bb[0][0]
            out["builder_died_after"] = (bl["died"] - rec["born"]) if (bl and bl["died"] is not None) else None
            out["_bid"] = bid
        return out

    # per-builder build lists for the never analysis (built once)
    builds_by_bot = {}
    for (r, tx, ty), lst in ctx.build_at.items():
        for (bid, team, bx, by) in lst:
            builds_by_bot.setdefault(bid, []).append((r, tx, ty))
    for v in builds_by_bot.values():
        v.sort()

    for st in G.iter_states(path):
        r = st.r
        g = G.flow_graph(st, S)
        reach = G._reach_core(g)
        # chain history for the cover count (belts of S in the core reach, all occupied tiles)
        chain = frozenset(t for t in reach if g["nodes"].get(t) in BELTS)
        occ = frozenset(st.bld.keys())
        if not chain_hist or chain_hist[-1][1] != chain or chain_hist[-1][2] != occ:
            chain_hist.append((r, chain, occ))
        # enemy spikes born now: contact with our live chain belts
        for l in births.get(r, ()):
            sp = (l["x"], l["y"])
            nch = sum(1 for dx, dy in N8 if (sp[0] + dx, sp[1] + dy) in chain)
            nbelt = sum(1 for dx, dy in N8 if (st.bld.get((sp[0] + dx, sp[1] + dy)) or {}).get("kind") in BELTS
                        and (st.bld[(sp[0] + dx, sp[1] + dy)]["team"] == S))
            nhar = sum(1 for dx, dy in N8 if (st.bld.get((sp[0] + dx, sp[1] + dy)) or {}).get("kind") == "harvester"
                       and st.bld[(sp[0] + dx, sp[1] + dy)]["team"] == S)
            spikes_out[l["id"]] = {"id": l["id"], "born": r, "died": l["died"], "x": sp[0], "y": sp[1], "core_d": core_d(sp),
                                   "n_chain_adj": nch, "n_belt_adj": nbelt, "n_harv_adj": nhar}
        ids_now = set(e["id"] for e in st.ents)
        # harvesters alive now
        cur = set()
        for (x, y), b in st.bld.items():
            if b["team"] != S or b["kind"] != "harvester" or ctx.env((x, y)) != G.ORE_TI:
                continue
            hid = b["id"]
            cur.add(hid)
            rec = harv.get(hid)
            if rec is None:
                l = ctx.byid[hid]
                rec = harv[hid] = {"id": hid, "x": x, "y": y, "born": l["born"], "died": l["died"], "core_d": core_d((x, y)),
                                   "first_conn": None, "state": None, "cuts": [], "open": None, "conn_rounds": 0, "alive_rounds": 0, "conn_iv": []}
            rec["alive_rounds"] += 1
            p = (x, y)
            conn = p in reach
            if conn:
                rec["conn_rounds"] += 1
                if rec["conn_iv"] and rec["conn_iv"][-1][1] == r - 1:
                    rec["conn_iv"][-1][1] = r
                else:
                    rec["conn_iv"].append([r, r])
                if rec["first_conn"] is None:
                    rec["first_conn"] = r
                    rec["chain0"] = chain_features(ctx, st, g, reach, p, S)
                if rec["open"] is not None:
                    cu = rec["open"]
                    cu["reconn_r"] = r
                    cu["reconn"] = reconn_info(ctx, st, g, reach, p, S, r, cu, rec)
                    rec["open"] = None
                rec["state"] = "conn"
            else:
                if rec["state"] == "conn" and prev is not None:
                    cu = cut_event(ctx, S, E, rec, prev, st, g, reach, r, core_d)
                    cu["idx"] = len(rec["cuts"])
                    if rec["cuts"]:
                        pc = rec["cuts"][-1]
                        cu["same_spike_as_prev"] = (cu.get("spike") is not None and pc.get("spike") is not None and cu["spike"]["id"] == pc["spike"]["id"])
                        pc["recut"] = {"r": r, "cause": cu["cause"], "same_spike": cu["same_spike_as_prev"]}
                    rec["cuts"].append(cu)
                    rec["open"] = cu
                    rec["state"] = "disc"
                elif rec["state"] is None:
                    rec["state"] = "never"
        # harvesters that disappeared at this round
        for hid, rec in harv.items():
            if hid not in cur and "r_last" not in rec and prev is not None and rec["died"] is not None and rec["died"] <= r:
                finalize(rec, prev[0], prev[1], prev[2], r - 1)
        prev = (st, g, reach)
        last = r
    for hid, rec in harv.items():
        if "r_last" not in rec:
            finalize(rec, prev[0], prev[1], prev[2], last)
    # builder info for never harvesters
    for rec in harv.values():
        nv = rec.get("never")
        if not nv:
            continue
        bid = nv.pop("_bid", None)
        p = (rec["x"], rec["y"])
        b0 = rec["born"]
        # our belts ever built within Chebyshev 2 / 6 of the harvester while it stood
        nv["belts_built_near2"] = sum(1 for l in ctx.life if l["team"] == S and l["kind"] in BELTS and cheb((l["x"], l["y"]), p) <= 2 and b0 <= l["born"] <= rec["r_last"])
        nv["belts_built_near6"] = sum(1 for l in ctx.life if l["team"] == S and l["kind"] in BELTS and cheb((l["x"], l["y"]), p) <= 6 and b0 <= l["born"] <= rec["r_last"])
        if bid is not None:
            lst = builds_by_bot.get(bid, [])
            win = [x for x in lst if b0 <= x[0] <= b0 + 30 and (x[1], x[2]) != p]
            nv["builder_builds_30"] = len(win)
            nv["builder_builds_30_near"] = sum(1 for x in win if cheb((x[1], x[2]), p) <= 6)
            nv["builder_builds_30_belts"] = sum(1 for x in win if (x[1], x[2]) != p and ctx_kind_at(ctx, (x[1], x[2]), x[0], S) in BELTS)
            pos = ctx.bpos.get(bid, {})
            for k in (10, 30):
                q = pos.get(b0 + k)
                nv["builder_dist_%d" % k] = cheb(q, p) if q else None
            bl = ctx.byid.get(bid)
            nv["builder_first_build_after"] = (min((x[0] for x in win), default=None))
    rounds_h = [x[0] for x in chain_hist]

    def cover(sx, ref):
        i = bisect.bisect_right(rounds_h, ref) - 1
        if i < 0:
            return {"ref": ref, "n_cand": 0, "rank": None, "why": "no_state"}
        _, chain, occ = chain_hist[i]
        cand = {}
        for t in chain:
            for dx, dy in N8:
                q = (t[0] + dx, t[1] + dy)
                if q in occ or q in block:
                    continue
                e = ctx.env(q)
                if e is None or e in (G.WALL, G.VOID):
                    continue
                if core_d(q) > 4:
                    continue
                cand[q] = cand.get(q, 0) + 1
        order = sorted(cand, key=lambda q: (-cand[q], core_d(q), q))
        out = {"ref": ref, "n_cand": len(order)}
        if sx in cand:
            out["rank"] = order.index(sx) + 1
            out["why"] = "in_E"
        else:
            out["rank"] = None
            if ctx.env(sx) in (G.WALL, G.VOID, None):
                out["why"] = "wall"
            elif sx in block:
                out["why"] = "block"
            elif core_d(sx) > 4:
                out["why"] = "outside4"
            elif sx in occ:
                out["why"] = "occupied_at_ref"
            else:
                out["why"] = "no_chain_adj_at_ref"
        return out

    for rec in harv.values():
        for cu in rec["cuts"]:
            sp = cu.get("spike")
            if sp:
                sp["cover"] = cover((sp["x"], sp["y"]), sp["born"] - 1)
    return {"harv": list(harv.values()), "spikes": spikes_out, "core": sorted(core), "N": ctx.N}


def chain_features(ctx, st, g, reach, p, S):
    P, dist, dcore = path_info(g, reach, p)
    chain = [t for t in P if t != p]
    bridges = 0
    for t in chain:
        if p not in G._reach_core(g, removed=t):
            bridges += 1
    mines = set()
    barr = set()
    tur = set()
    for t in chain:
        for dx, dy in N8:
            q = (t[0] + dx, t[1] + dy)
            b = st.bld.get(q)
            if b is None or b["team"] != S:
                continue
            if b["kind"] == "mine":
                mines.add(q)
            elif b["kind"] == "barrier":
                barr.add(q)
    for q, b in st.bld.items():
        if b["team"] == S and b["kind"] in ("gunner", "sentinel", "launcher", "spike") and any(cheb(q, t) <= 2 for t in chain):
            tur.add(q)
    return {"len": dcore, "n_chain": len(chain), "n_splitters": sum(1 for t in chain if g["nodes"].get(t) == "splitter"),
            "bridges": bridges, "mines_adj": len(mines), "barriers_adj": len(barr), "turrets_near": len(tur),
            "max_core_d": max([min(cheb(t, q) for q in ctx.core[S]) for t in chain] or [0])}


def cut_event(ctx, S, E, rec, prev, st, g, reach, r, core_d):
    st0, g0, reach0 = prev
    p = (rec["x"], rec["y"])
    P, dist, dcore = path_info(g0, reach0, p)
    chain = [t for t in P if t != p]
    removed, rotated = [], []
    for t in chain:
        b0 = st0.bld[t]
        b1 = st.bld.get(t)
        if b1 is None or b1["id"] != b0["id"]:
            removed.append(t)
        elif b1["dir"] != b0["dir"]:
            rotated.append(t)
    crit = [t for t in removed if p not in G._reach_core(g0, removed=t)]
    pool = crit if crit else removed
    cu = {"r": r, "n_removed": len(removed), "n_rotated": len(rotated), "n_critical": len(crit), "chain_len": dcore, "n_chain": len(chain),
          "harv_conn_rounds_before": rec["conn_rounds"], "harv_age": r - rec["born"]}
    causes = []
    for t in removed:
        b0 = st0.bld[t]
        causes.append(ctx.cause(r, b0["id"], S, t[0], t[1]))
    cu["removed_causes"] = causes
    if not pool:
        cu["cause"] = "core_destroyed" if st.core[S] is None else ("rotated" if rotated else "no_change_on_path")
        cu["kind"] = None
        return cu
    t = min(pool, key=lambda x: (dist[x], x))
    b0 = st0.bld[t]
    l = ctx.byid[b0["id"]]
    cu.update({"tile": t, "bid": b0["id"], "kind": b0["kind"], "built": l["born"], "age": r - l["born"], "d_core": core_d(t),
               "d_harv": cheb(t, p), "path_pos": dist[t], "cause": ctx.cause(r, b0["id"], S, t[0], t[1]), "cut_r": r})
    cu["n_removed_other_causes"] = sorted(set(c for c in causes))
    if cu["cause"] == "spike":
        cu["spike"] = spike_info(ctx, S, E, st0, g0, reach0, b0["id"], t, l, r, core_d, chain)
    elif cu["cause"] == "builder":
        pass
    return cu


def spike_info(ctx, S, E, st0, g0, reach0, bid, t, l, r, core_d, chain):
    tile = t
    cands = [(fr, fk, fx, fy) for (fr, ft, fk, fx, fy) in ctx.fire_at.get(tile, ()) if ft == E and fk == "spike" and l["born"] <= fr <= r]
    sp = None
    if cands:
        # earliest-born spike that fired at the tile during the building's life
        best = None
        for (fr, fk, fx, fy) in cands:
            for s in ctx.spikes[E]:
                if (s["x"], s["y"]) == (fx, fy) and s["born"] <= fr and (s["died"] is None or s["died"] >= fr):
                    if best is None or s["born"] < best["born"]:
                        best = s
        sp = best
    how = "fired_at_tile"
    if sp is None:
        how = "adjacent_fired"
        best = None
        for fr in (r, r - 1):
            for (ft, fk, fx, fy, tx, ty) in ctx.fires.get(fr, []):
                if ft == E and fk == "spike" and cheb((fx, fy), tile) <= 1:
                    for s in ctx.spikes[E]:
                        if (s["x"], s["y"]) == (fx, fy) and s["born"] <= fr and (s["died"] is None or s["died"] >= fr):
                            if best is None or s["born"] < best["born"]:
                                best = s
        sp = best
    if sp is None:
        return None
    sx = (sp["x"], sp["y"])
    rb = l["born"]
    rp = sp["born"]
    # chain tiles on the spike's 8 neighbours: on the harvester path (at r-1), and all belts of S, at placement and at cut
    n_path_cut = sum(1 for dx, dy in N8 if (sx[0] + dx, sx[1] + dy) in chain)
    n_belt_cut = sum(1 for dx, dy in N8 if (st0.bld.get((sx[0] + dx, sx[1] + dy)) or {}).get("kind") in BELTS and st0.bld[(sx[0] + dx, sx[1] + dy)]["team"] == S)
    # tile status when the cut building was built
    if rp <= rb:
        tile_at_build = "spike_first"
    else:
        occ = tile_occupant(ctx, sx, rb)
        tile_at_build = "empty" if occ is None else "occupied_" + occ
    # builder who placed the spike
    ba = [b for b in ctx.build_at.get((rp, sx[0], sx[1]), []) if b[1] == E]
    placer = ba[0][0] if ba else None
    fs_any = fs_bot = None
    lead_any = lead_bot = None
    if placer is not None and placer in ctx.byid:
        bl = ctx.byid[placer]
        pos = ctx.bpos.get(placer, {})
        for rr in range(bl["born"], rp + 1):
            q = pos.get(rr)
            if q is None:
                continue
            if fs_any is None and ctx.visible(S, q, rr):
                fs_any = rr
            if fs_bot is None and ctx.visible(S, q, rr, bots_only=True):
                fs_bot = rr
            if fs_any is not None and fs_bot is not None:
                break
    vis10_any = vis10_bot = 0
    if placer is not None and placer in ctx.byid:
        pos = ctx.bpos.get(placer, {})
        for rr in range(max(rp - 10, 0), rp + 1):
            q = pos.get(rr)
            if q is None:
                continue
            vis10_any += ctx.visible(S, q, rr)
            vis10_bot += ctx.visible(S, q, rr, bots_only=True)
    win_any = win_bot = False
    for rr in range(rp, r):
        win_any = win_any or ctx.visible(S, sx, rr)
        win_bot = win_bot or ctx.visible(S, sx, rr, bots_only=True)
    return {"id": sp["id"], "how": how, "vis10_any": vis10_any, "vis10_bot": vis10_bot, "tile_vis_window_any": win_any, "tile_vis_window_bot": win_bot, "x": sx[0], "y": sx[1], "born": rp, "d_core": core_d(sx), "n_path_nbrs_at_cut": n_path_cut,
            "n_belt_nbrs_at_cut": n_belt_cut, "tile_at_build": tile_at_build, "placer": placer,
            "first_seen_any": fs_any, "first_seen_bot": fs_bot,
            "seen_before_any": (fs_any is not None and fs_any < rp), "seen_before_bot": (fs_bot is not None and fs_bot < rp),
            "seen_at_place_any": (fs_any is not None and fs_any <= rp), "lead_any": (rp - fs_any) if fs_any is not None else None,
            "placer_born": ctx.byid[placer]["born"] if placer in ctx.byid else None,
            "spike_to_cut": r - rp, "bld_built_before_spike": rb < rp, "bld_age_at_spike": rp - rb}


def ctx_kind_at(ctx, tile, r, S):
    for l in ctx.life:
        if l["team"] == S and (l["x"], l["y"]) == tile and l["born"] == r and l["kind"] != "builder_bot":
            return l["kind"]
    return None


def tile_occupant(ctx, tile, r):
    for l in ctx.life:
        if l["kind"] in ("builder_bot",):
            continue
        if (l["x"], l["y"]) == tile and ctx.alive(l, r):
            return l["kind"] + "_" + l["team"]
    return None


def reconn_info(ctx, st, g, reach, p, S, r, cu, rec):
    P, dist, dcore = path_info(g, reach, p)
    chain = [t for t in P if t != p]
    new = [t for t in chain if ctx.byid[st.bld[t]["id"]]["born"] >= cu["r"]]
    builders = set()
    for t in new:
        b = ctx.byid[st.bld[t]["id"]]
        for (bid, team, bx, by) in ctx.build_at.get((b["born"], t[0], t[1]), []):
            if team == S:
                builders.add(bid)
    hb = [b for b in ctx.build_at.get((rec["born"], rec["x"], rec["y"]), []) if b[1] == S]
    return {"delay": r - cu["r"], "n_new": len(new), "builders": sorted(builders), "same_builder_as_harvester": bool(hb and hb[0][0] in builders),
            "same_tile": ("tile" in cu and cu["tile"] in new), "new_chain_len": dcore}
