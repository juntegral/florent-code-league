"""Chain protection, two arms (docs/decisions.md 03:10 and 10:20 entries; experiments/2026-11-20-v9-local/predictions.md).

chain.cut_aware (graph arm)
  flow     from this builder's map memory: my harvester -> my conveyors -> my core. A conveyor has one output, so each
           conveyor has one downstream path; a harvester's outlets are the adjacent conveyors of mine that accept from it
           (not its output side, doc:1167) and reach the core, or my core itself. Its cut tiles are the tiles common to
           all its outlet paths (none when it touches the core). Weight of a tile = harvesters it would cut off
           (tools/replay/graphfeat.py's cut definition for a one-output flow; v9 builds no splitters).
  build    a new chain is a cheapest path: each tile costs 1 + expo_cost x exposure (2 in reach of a known enemy turret,
           1 on the enemy's side of my core); joining an existing line at conveyor q adds join_cost x the sum over q's
           downstream tiles of exposure x (weight + 1).
  guard    a cut tile of weight >= min_w that is in reach of a known enemy turret, damaged, or has an enemy builder
           within pre_dist (Chebyshev) is protected first, in the order: weight, harvesters routed through it, distance
           to my core (the tie-break fixed in decisions.md 03:10), then distance to this builder.
chain.local_guard (graph-free arm)
  guard    only a conveyor or harvester of mine that a threat touches: damaged, or in reach of a known enemy turret.
           Nearest to this builder first. No flow, no cut.
Both arms protect the same way: against a turret, a spike of mine beside it (a spike hits all 8 tiles around it,
R-SPK-01) and then heal; otherwise stand beside the tile and heal it when hurt (4 HP for 1 Ti, R-HEAL-01)."""
import heapq

from fcode import Direction, EntityType, Position

import spikes
from mapmem import K_CONV, K_CORE, K_HARV

DV = {Direction.NORTH: (0, -1), Direction.NORTHEAST: (1, -1), Direction.EAST: (1, 0), Direction.SOUTHEAST: (1, 1),
      Direction.SOUTH: (0, 1), Direction.SOUTHWEST: (-1, 1), Direction.WEST: (-1, 0), Direction.NORTHWEST: (-1, -1)}


# ---------------------------------------------------------------- flow and cuts

def flow(mem):
    """(w, thru, down): w tile -> harvesters cut off by losing it; thru tile -> harvesters routed through it;
    down(q) -> list of my conveyor tiles from q to my core, or None."""
    memo = {}

    def down(j):
        seq = []
        seen = set()
        k = j
        res = None
        while True:
            if k in memo:
                p = memo[k]
                res = None if p is None else seq + p
                break
            if k in seen or len(seq) > 80 or mem.bkind[k] != K_CONV or mem.bteam[k] != 1:
                break
            seen.add(k)
            seq.append(k)
            d = mem.bdir[k] - 1
            if d < 0:
                break
            nx = mem.step(k, d)
            if nx < 0:
                break
            if mem.bkind[nx] == K_CORE and mem.bteam[nx] == 1:
                res = seq
                break
            k = nx
        for i, s in enumerate(seq):
            memo[s] = None if res is None else res[i:]
        return res

    w = {}
    thru = {}
    for h in mem.harv:
        outs = []
        direct = False
        for v, d in mem.nbrs(h):
            if mem.bteam[v] != 1:
                continue
            if mem.bkind[v] == K_CORE:
                direct = True
                break
            if mem.bkind[v] == K_CONV:
                od = mem.bdir[v] - 1
                if od >= 0 and mem.step(v, od) == h:
                    continue                      # its output side faces the harvester: it does not accept from it
                p = down(v)
                if p is not None:
                    outs.append(p)
        if direct or not outs:
            continue
        common = set(outs[0])
        allp = set(outs[0])
        for p in outs[1:]:
            common &= set(p)
            allp |= set(p)
        for t in common:
            w[t] = w.get(t, 0) + 1
        for t in allp:
            thru[t] = thru.get(t, 0) + 1
    return w, thru, down


def cover(mem):
    """Tiles in reach of the enemy turrets I know: tile -> turret tile (a spike's 8 neighbours, R-SPK-01; a sentinel's
    line 5 straight / 4 diagonal, a gunner's 3 / 2, R-TUR-02, without line-of-fire checks). Launchers are left out."""
    W = mem.W
    H = mem.H
    out = {}
    for t, (et, dr) in mem.eturrets.items():
        x = t % W
        y = t // W
        if et == EntityType.SPIKE:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if (dx or dy) and 0 <= x + dx < W and 0 <= y + dy < H:
                        out.setdefault((y + dy) * W + x + dx, t)
        elif et in (EntityType.SENTINEL, EntityType.GUNNER) and dr in DV:
            vx, vy = DV[dr]
            diag = vx != 0 and vy != 0
            n = (4 if diag else 5) if et == EntityType.SENTINEL else (2 if diag else 3)
            for s in range(1, n + 1):
                gx = x + vx * s
                gy = y + vy * s
                if not (0 <= gx < W and 0 <= gy < H):
                    break
                out.setdefault(gy * W + gx, t)
    return out


def state(b, r):
    """Flow, cuts and cover of this builder's memory, once per round."""
    if getattr(b, "cg_r", -1) != r:
        b.cg_r = r
        b.cg_flow = flow(b.mem)
        b.cg_cov = cover(b.mem)
    return b.cg_flow, b.cg_cov


def exposure(b, cov):
    mem = b.mem
    c = b.core_xy()
    en = mem.enemy_guess(c) if c is not None else None
    W = b.W
    dce = (abs(en[0] - c[0]) + abs(en[1] - c[1])) if (c is not None and en is not None) else None

    def e(i):
        v = 2 if i in cov else 0
        if dce is not None and abs(i % W - en[0]) + abs(i // W - en[1]) < dce:
            v += 1
        return v
    return e


# ---------------------------------------------------------------- build: cut-aware chain search

def chain_path(b, sources, goals, r):
    """Cheapest conveyor path (same output form as nav.chain_bfs: [(tile, outdir), ...] from the goal end to the
    receiver end), or None."""
    mem = b.mem
    cc = b.cfg["chain"]
    (w, thru, down), cov = state(b, r)
    ex = exposure(b, cov)
    env = mem.env
    bk = mem.bkind
    mines = mem.mines
    if mines:
        goals = set(g for g in goals if g not in mines)
    N = mem.N
    INF = 1 << 30
    dist = [INF] * N
    par = [-1] * N
    outd = [0] * N
    hp = []
    for s, dr in sources:
        if env[s] not in (0, 1) or bk[s] != 0 or s in mines:
            continue
        tgt = mem.step(s, dr)
        j = 0
        if tgt >= 0 and bk[tgt] == K_CONV:
            p = down(tgt)
            if p:
                j = cc["join_cost"] * sum(ex(t) * (w.get(t, 0) + 1) for t in p)
        c0 = 1 + cc["expo_cost"] * ex(s) + j
        key = (c0, 1 if env[s] == 0 else 0)
        if key < (dist[s], 0):
            dist[s] = c0
            par[s] = -1
            outd[s] = dr
            heapq.heappush(hp, (c0, 1 if env[s] == 0 else 0, s))
    best = None
    while hp:
        c, u_unk, u = heapq.heappop(hp)
        if c > dist[u]:
            continue
        if u in goals:
            best = u
            break
        for v, d in mem.nbrs(u):
            e = env[v]
            if (e == 0 or e == 1) and bk[v] == 0 and v not in mines:
                nc = c + 1 + cc["expo_cost"] * ex(v)
                if nc < dist[v]:
                    dist[v] = nc
                    par[v] = u
                    outd[v] = (d + 2) % 4
                    heapq.heappush(hp, (nc, u_unk + (1 if e == 0 else 0), v))
    if best is None:
        return None
    path = []
    u = best
    while u != -1:
        path.append((u, outd[u]))
        u = par[u]
    return path


# ---------------------------------------------------------------- guard

def _damaged(b, ct):
    """My conveyors and harvesters in vision with hp < max."""
    out = set()
    W = b.W
    for bid in ct.get_nearby_buildings():
        try:
            if ct.get_team(bid) != ct.get_team():
                continue
            et = ct.get_entity_type(bid)
            if et not in (EntityType.CONVEYOR, EntityType.HARVESTER):
                continue
            if ct.get_hp(bid) < ct.get_max_hp(bid):
                p = ct.get_position(bid)
                out.add(p.y * W + p.x)
        except Exception:
            continue
    return out


def _enemy_builders(ct):
    out = []
    me = ct.get_team()
    for u in ct.get_nearby_units():
        try:
            if ct.get_team(u) != me and ct.get_entity_type(u) == EntityType.BUILDER_BOT:
                out.append(ct.get_position(u))
        except Exception:
            continue
    return out


def candidates(b, ct, r, mode):
    mem = b.mem
    W = b.W
    cc = b.cfg["chain"]
    pos = ct.get_position()
    dmg = _damaged(b, ct)
    out = []
    if mode == "graph":
        (w, thru, down), cov = state(b, r)
        if not w:
            return out
        foes = _enemy_builders(ct) if any(v >= cc["min_w"] for v in w.values()) else []
        for t, wt in w.items():
            if wt < cc["min_w"]:
                continue
            x = t % W
            y = t // W
            md = abs(x - pos.x) + abs(y - pos.y)
            if md > cc["guard_reach"]:
                continue
            near = any(max(abs(f.x - x), abs(f.y - y)) <= cc["pre_dist"] for f in foes)
            if t in cov or t in dmg or near:
                out.append(((-wt, -thru.get(t, 0), b.dist_core(t), md), t, cov.get(t)))
    else:
        cov = cover(mem)
        for t in set(mem.conv) | set(mem.harv):
            if t in cov or t in dmg:
                x = t % W
                y = t // W
                md = abs(x - pos.x) + abs(y - pos.y)
                if md <= cc["guard_reach"]:
                    out.append(((md,), t, cov.get(t)))
    out.sort()
    return out


def guard(b, ct, r, mode):
    """Returns True when the turn was used."""
    cc = b.cfg["chain"]
    mem = b.mem
    W = b.W
    st = getattr(b, "cg", None)
    if st is not None and (r - st["since"] > cc["guard_rounds"] or mem.bteam[st["t"]] != 1):
        st = None
    if st is not None and r >= st["recheck"]:
        st["recheck"] = r + 5
        cs = candidates(b, ct, r, mode)
        if not cs or all(c[1] != st["t"] for c in cs):
            st = None                                   # no longer threatened: back to work
    if st is None:
        if r < getattr(b, "cg_next", 0):
            b.cg = None
            return False
        b.cg_next = r + 2
        cs = candidates(b, ct, r, mode)
        if not cs:
            b.cg = None
            return False
        _, t, src = cs[0]
        st = {"t": t, "src": src, "since": r, "recheck": r + 5, "spike": None}
        b.stats["cg_guards"] = b.stats.get("cg_guards", 0) + 1
    b.cg = st
    t = st["t"]
    src = st["src"]
    pos = ct.get_position()
    here = pos.y * W + pos.x
    esp = spikes.enemy_spikes(mem)
    # against a turret: a spike of mine beside it first, when affordable
    if src is not None and src in mem.eturrets and spikes.my_spike_near(mem, src) is None and \
            ct.get_global_resources() >= ct.get_spike_cost() + b.cfg["spike"]["reserve"]:
        if st["spike"] is None or mem.bkind[st["spike"]] != 0:
            c = b.core_xy()
            en = mem.enemy_guess(c)
            best = None
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    gx = src % W + dx
                    gy = src // W + dy
                    if (dx or dy) and 0 <= gx < W and 0 <= gy < b.H:
                        g = gy * W + gx
                        if spikes.spot_ok(b, g, en):
                            sd = spikes.stands(b, g, esp)
                            if sd:
                                d = min(abs(v % W - pos.x) + abs(v // W - pos.y) for v in sd)
                                if best is None or d < best[0]:
                                    best = (d, g)
            st["spike"] = best[1] if best else None
        if st["spike"] is not None:
            g = st["spike"]
            res = spikes.build_at(b, ct, g, spikes.stands(b, g, esp) or [], ("cg", g))
            if res == "built":
                b.stats["cg_spikes"] = b.stats.get("cg_spikes", 0) + 1
                b.ev("guard spike at (%d,%d) for (%d,%d)" % (g % W, g // W, t % W, t // W))
                return True
            if res == "going":
                return True
            st["spike"] = None
    # beside the tile: heal it when hurt
    if mem.dir_between(here, t) >= 0:
        P = Position(t % W, t // W)
        bid = ct.get_tile_building_id(P)
        if bid is not None and ct.get_hp(bid) < ct.get_max_hp(bid) and ct.can_heal(P):
            ct.heal(P)
            b.did = True
            b.stats["cg_heals"] = b.stats.get("cg_heals", 0) + 1
        return True
    stand = [v for v, d in mem.nbrs(t) if b.standable(v) and v not in mem.mines and not spikes.in_reach(W, v, esp)]
    if not stand:
        b.cg = None
        return False
    res = b.go(ct, set(stand), ("cgs", t))
    if res == "nopath":
        b.cg = None
        return False
    return True
