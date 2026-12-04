"""Searches on Mem: walking (cardinal steps) and the conveyor field (docs/build-v16-2026-12-02.md 2.2, 10 "nav").

Walking (docs/florent-docs.md 960-990): a builder moves one tile N/E/S/W per round; it can stand on empty, ore,
conveyor / splitter (either team) and mine tiles; walls, void, harvesters, barriers, turrets, cores and other builders
block. The walking distance is the 4-neighbour breadth-first distance over those tiles (Manhattan only without walls).

walk() / walk_dist_field(): unseen tiles (terrain outside vision cannot be read, R-VIS-02) count as open; every call
plans again from the current memory, so a wall found on the way changes the next step and a tile known blocked is never
passed (checked on hand maps, experiments/2026-12-02-v16/nav_test.py). The mirror / pit fill below did not change
results there (dev pairs, docs/build-v16-2026-12-02.md 10), so these two keep the plain rule.
goal_field() / open_tile() (the launcher planner, hop.py) also read the terrain guess mem._nf, never written into
mem.env (writing the pit into mem.env changed what builders explore: dev island games 4 lost):
  1 the pit is known from round 0 (ct.get_pit()): its void tiles;
  (the mirror fill of unseen tiles was removed 2026-12-03: recorded tiles only, user ruling)
Tiles next to a known enemy spike are left out while another walk exists (the spike's 8-tile reach, "Spike").

chain_field(): multi-source breadth-first from every receiver (own conveyors, the own core) outward over tiles a conveyor
can be built on; each tile gets the direction its conveyor would face (toward the receiver it came from)."""
from collections import deque

from const import CD, LINE_CAP, E_TI, E_UNK, E_VOLT, E_VOID, E_WALL, K_BAR, K_CONV, K_CORE, K_HARV, K_MINE, K_NONE, K_SPIKE, \
    K_SPLIT, T_ENEMY, T_OWN

INF = 9999


# ---------------------------------------------------------------- terrain memory with the pit (recorded tiles only)
def prep(mem):
    """mem._nf for unseen tiles: the pit's void tiles from ct.get_pit() (once). No mirror fill (2026-12-03)."""
    if not hasattr(mem, "_nf"):
        mem._nf = bytearray(mem.N)
        mem._nf_sym = None
        mem._nf_r = -1
        _pit_fill(mem)
    # 2026-12-03 user ruling: planning uses recorded tiles only - the mirror fill is gone, the pit stays (ct.get_pit()
    # is a fact given at round 0, not a guess).


def _pit_fill(mem):
    pit = mem.pit
    if pit is None:
        return
    try:
        axis, at, w = pit
        for k in range(at, at + w):
            if axis == "x":
                for y in range(mem.H):
                    mem._nf[y * mem.W + k] = E_VOID
            else:
                for x in range(mem.W):
                    mem._nf[k * mem.W + x] = E_VOID
    except Exception:
        pass


def sym_of(mem):
    """The map's symmetry when it is known: the only one left in mem.syms, or the one that maps our core onto the seen
    enemy core (maps are point- or line-symmetric, user ruling 2026-12-02 18:xx)."""
    if len(mem.syms) == 1:
        return mem.syms[0]
    if mem.ecore is not None and mem.core is not None:
        hit = [s for s in mem.syms if mem.core_image(s) == mem.ecore]
        if len(hit) == 1:
            return hit[0]
    return None


def terrain(mem, i):
    """Terrain code of tile i: seen, else the mirror's (E_UNK when neither)."""
    e = mem.env[i]
    if e:
        return e
    nf = getattr(mem, "_nf", None)
    return nf[i] if nf is not None else E_UNK


def open_tile(mem, v):
    """A builder may stand on v as far as this unit knows (unseen and unmirrored tiles count as open)."""
    e = mem.env[v] or mem._nf[v]
    if e == E_WALL or e == E_VOID:
        return False
    k = mem.bk[v]
    return k == K_NONE or k == K_CONV or k == 3 or (k == K_MINE and mem.bt[v] == T_OWN)


def walk(mem, start, goals, avoid=None, limit=4000, danger=None, stay=False):
    """First cardinal direction index of a shortest walk from start to any goal, and its length; None if none.
    goals: set of tiles. avoid: tiles treated as blocked (not the goals). With no walk round danger the walk through
    it is taken; stay=True: not when its first step goes from a safe tile into danger (None: stay put)."""
    if start in goals:
        return (-1, 0)
    res = _walk(mem, start, goals, avoid, limit, danger)
    if res is None and danger:
        res = _walk(mem, start, goals, avoid, limit, None)
        if stay and res is not None and res[0] >= 0 and start not in danger:
            dx, dy = CD[res[0]]
            v = start + dy * mem.W + dx
            if v in danger and v not in goals:
                return None
    return res


def _walk(mem, start, goals, avoid, limit, danger):
    W, H = mem.W, mem.H
    env, bk, bt = mem.env, mem.bk, mem.bt
    first = {start: -1}
    dist = {start: 0}
    dq = deque([start])
    sx0, sy0 = start % W, start // W
    occ = mem.obot | set(mem.ebot)
    n = 0
    while dq:
        u = dq.popleft()
        n += 1
        if n > limit:
            return None
        ux, uy = u % W, u // W
        du = dist[u]
        for d, dx, dy in mem.cd4:
            vx, vy = ux + dx, uy + dy
            if vx < 0 or vy < 0 or vx >= W or vy >= H:
                continue
            v = vy * W + vx
            if v in dist:
                continue
            isgoal = v in goals
            e = env[v]
            if e == E_WALL or e == E_VOID:
                continue
            k = bk[v]
            if not (k == K_NONE or k == K_CONV or k == 3 or (k == K_MINE and bt[v] == T_OWN)):
                continue
            if avoid is not None and v in avoid and not isgoal:
                continue
            if danger is not None and v in danger and not isgoal:
                continue
            if v in occ and abs(vx - sx0) + abs(vy - sy0) <= 2:
                continue
            dist[v] = du + 1
            first[v] = d if u == start else first[u]
            if isgoal:
                return (first[v], du + 1)
            dq.append(v)
    return None


def walk_dist_field(mem, start, limit=3000, danger=None):
    """Distances from start to every reachable standable tile (dict)."""
    W, H = mem.W, mem.H
    env, bk, bt = mem.env, mem.bk, mem.bt
    dist = {start: 0}
    dq = deque([start])
    n = 0
    while dq and n < limit:
        u = dq.popleft()
        n += 1
        ux, uy = u % W, u // W
        for _d, dx, dy in mem.cd4:
            vx, vy = ux + dx, uy + dy
            if vx < 0 or vy < 0 or vx >= W or vy >= H:
                continue
            v = vy * W + vx
            if v in dist:
                continue
            e = env[v]
            if e == E_WALL or e == E_VOID:
                continue
            k = bk[v]
            if not (k == K_NONE or k == K_CONV or k == 3 or (k == K_MINE and bt[v] == T_OWN)):
                continue
            if danger is not None and v in danger:
                continue
            dist[v] = dist[u] + 1
            dq.append(v)
    return dist


def goal_field(mem, goals, start=None, limit=3000, danger=None):
    """Walking rounds from every tile to the nearest goal (reverse breadth-first from the goals; dict). Builders standing
    within Manhattan 2 of start block (they may still be there next round); goals are kept even in danger."""
    prep(mem)
    W, H = mem.W, mem.H
    env, nf, bk, bt = mem.env, mem._nf, mem.bk, mem.bt
    occ = ()
    if start is not None:
        sx0, sy0 = start % W, start // W
        occ = {o for o in (mem.obot | set(mem.ebot)) if abs(o % W - sx0) + abs(o // W - sy0) <= 2}
    dist = {}
    dq = deque()
    for g in goals:
        dist[g] = 0
        dq.append(g)
    n = 0
    while dq and n < limit:
        u = dq.popleft()
        n += 1
        ux, uy = u % W, u // W
        du = dist[u] + 1
        for _d, dx, dy in mem.cd4:
            vx, vy = ux + dx, uy + dy
            if vx < 0 or vy < 0 or vx >= W or vy >= H:
                continue
            v = vy * W + vx
            if v in dist:
                continue
            e = env[v] or nf[v]
            if e == E_WALL or e == E_VOID:
                continue
            k = bk[v]
            if not (k == K_NONE or k == K_CONV or k == 3 or (k == K_MINE and bt[v] == T_OWN)):
                if v != start:
                    continue
            if v in occ or (danger is not None and v in danger and v != start):
                continue
            dist[v] = du
            dq.append(v)
    return dist


def own_clear(mem, v):
    """v holds our own spike or barrier that a line may take (destroy is free and gives its scale back,
    docs/florent-docs.md 1040, 1334): no enemy building or builder within Chebyshev 2 as remembered (a spike strikes
    its 8 neighbours, docs/florent-docs.md 1121: with an enemy 2 away it is guarding, the line goes round it).
    Server r130c5: a harvester's chain ended in our own spike in 653 samples of 70 games (lofoten A: spike (12,11)
    r357, conveyors (14,11),(13,11) built into it, harvester (15,11) cut r260-r996, ~1.5k Ti); local dovre A vs v75
    r500: ores (7,15),(14,14),(16,15),(1,25) out of reach only through our DEF spikes (scratchpad expan/blockall.py)."""
    if mem.bt[v] != T_OWN or mem.bk[v] not in (K_SPIKE, K_BAR):
        return False
    W, H = mem.W, mem.H
    vx, vy = v % W, v // W
    bk, bt, ebot = mem.bk, mem.bt, mem.ebot
    for y in range(max(0, vy - 2), min(H, vy + 3)):
        for x in range(max(0, vx - 2), min(W, vx + 3)):
            j = y * W + x
            if (bt[j] == T_ENEMY and bk[j] != K_NONE) or j in ebot:
                return False
    return not mem.spike_danger(v)


CLEAR_COST = 3   # chain_field: an own spike / barrier on the way costs like 3 more conveyors (a route round it first)


def chain_ok(mem, v, danger):
    e = mem.env[v]
    if e == E_WALL or e == E_VOID or e == E_TI or e == E_VOLT:
        return False
    k = mem.bk[v]
    if not (k == K_NONE or (mem.bt[v] == T_OWN and (k == K_MINE or (k == K_CONV and v not in mem.connected())))) \
            and not own_clear(mem, v):
        return False
    if danger is not None and v in danger:
        return False
    return True


# ---------------------------------------------------------------- placement exposure to enemy spikes (ECON.expose)
# An enemy spike strikes all 8 tiles around it for 12 every 4 rounds (docs/florent-docs.md 1121, 1370): a conveyor
# (20 HP) and a harvester (30 HP) beside it die before our answer clears it (ledger RESPONSE + SPIKE_LIFE rounds). So
# one spike site touching several of our pieces kills them all with one spike. Server v148 tiebreak losses
# (experiments/2026-12-04-v148econ/spikes.txt, scene_samso.txt): enemy spikes beside our harvester clusters and inlets
# at r39-65, Coreflood samso B spike (17,15) r48 killed harvesters (17,16) and (18,16) together; 1,144 of our line
# pieces died beside enemy spikes in 13 tiebreak losses.
# A spike site: a tile an enemy builder can build a spike on: no building of either team, not wall / void, not in the
# 4x4 block around our core (no spike may touch an enemy core, docs 1125), with a tile beside it to stand on.
# Empty ore is a site: the engine builds a spike on ORE_TITANIUM (fcode 2.6.0, scratchpad oretest: can_build_spike
# True and build_spike done on (11,5) / (8,1) fano).
# The Ti one spike there kills (ledger terms): each piece's rebuild price (harvester / conveyor cost at our scale) plus
# RATE x T for every harvester flow it stops (T = ledger.RESPONSE + ledger.SPIKE_LIFE: the rounds until our answer
# clears it): a harvester in reach stops its own flow, a conveyor in reach stops its line's (one harvester at least:
# the lower bound) unless a harvester of that line is already counted. Shared exposure is what the spike kills beyond
# the one piece it needed anyway (value - the largest single piece): two harvesters = harvester + RATE x T; a
# harvester and its own chain = one conveyor; a harvester and another line = conveyor + RATE x T; one piece = 0.
# It is weighted by the chance an enemy builder reaches the site before our defence answers: it walks
# depth = (enemy walk - our walk) / 2 rounds inside our side (from the midline where both walks are equal) and our
# defence answers within ledger.RESPONSE rounds, so p = min(1, RESPONSE / depth): 1 up to the midline and RESPONSE
# rounds past it, falling toward 0 far behind our lines (the economy keeps its speed where no enemy can come). Model
# (hypothesis): the server data has kills at our core's inlets too (d_ourcore 2), so p does not reach 0 there.
def expose_ctx(mem, hc, cc):
    """Hot spike sites (sites beside our pieces, p > 0) with their kill summary, or None. Cached 10 rounds per mem."""
    import ledger
    if mem.core is None:
        return None
    key = (mem.round // 10, hc, cc)
    if getattr(mem, "_expo_key", None) == key:
        return mem._expo
    W, H = mem.W, mem.H
    env, bk, bt = mem.env, mem.bk, mem.bt
    ec = mem.enemy_core_guess()
    if ec is None:
        import symm
        ec = symm.core_image(W, H, mem.core, mem.syms[0])
    # the two walk fields change only with terrain seen and are the costly part (a TLE at r37 / r40 on aland B when
    # rebuilt every 10 rounds with the sites): kept 50 rounds, or until the enemy core guess changes
    fkey = (mem.round // 50, ec)
    if getattr(mem, "_expo_fkey", None) == fkey:
        ours, theirs = mem._expo_f
    else:
        ours = walk_dist_field(mem, mem.idx(*mem.core), W * H)
        theirs = walk_dist_field(mem, mem.idx(*ec), W * H) if ec is not None and mem.inb(*ec) else {}
        mem._expo_fkey, mem._expo_f = fkey, (ours, theirs)
    RT = ledger.RATE * (ledger.RESPONSE + ledger.SPIKE_LIFE)
    conn = mem.connected()
    load, inlet = mem.loads()
    hlid = {}
    for h in mem.harv:
        if bk[h] == K_HARV and bt[h] == T_OWN:
            lid = ("h", h)
            for v, d in mem.nb4(h):
                if v in conn and inlet.get(v) is not None:
                    lid = inlet[v]
                    break
            hlid[h] = lid
    sites = {}
    seen = set()
    for t in list(hlid) + [c for c in mem.net if bk[c] in (K_CONV, K_SPLIT) and bt[c] == T_OWN]:
        for s in mem.nb8(t):
            if s in seen:
                continue
            seen.add(s)
            if env[s] == E_WALL or env[s] == E_VOID or bk[s] != K_NONE or mem.core_cheb(s, mem.core) <= 1:
                continue
            if not any(env[u] != E_WALL and env[u] != E_VOID and bk[u] in (K_NONE, K_CONV, K_SPLIT)
                       for u, _ in mem.nb4(s)):
                continue
            de = theirs.get(s)
            if de is None:
                continue
            depth = (de - ours.get(s, de)) / 2.0
            p = 1.0 if depth <= ledger.RESPONSE else ledger.RESPONSE / depth
            nh, hl, cl, sc, mx = 0, set(), set(), 0.0, 0.0
            for u in mem.nb8(s):
                if bt[u] != T_OWN:
                    continue
                if u in hlid:
                    nh += 1
                    hl.add(hlid[u])
                    sc += hc
                    mx = max(mx, hc + RT)
                elif bk[u] in (K_CONV, K_SPLIT) and u in mem.net:
                    sc += cc
                    lid = inlet.get(u) if u in conn else None
                    if lid is not None:
                        cl.add(lid)
                    mx = max(mx, cc + (RT if lid is not None else 0))
            sites[s] = (p, nh, hl, cl, sc, mx)
    near = set()                        # tiles beside a site with our pieces: elsewhere a new piece shares nothing
    for s0, e in sites.items():
        if e[1] or e[3] or e[4]:
            near.update(mem.nb8(s0))
    ctx = {"sites": sites, "RT": RT, "hc": hc, "cc": cc, "step": cc + ledger.RATE, "ours": ours, "theirs": theirs,
           "resp": ledger.RESPONSE, "near": near, "memo": {}}
    mem._expo_key, mem._expo = key, ctx
    return ctx


def expose_pair(mem, ctx, o, c):
    """Harvester on o beside ore c another builder has claimed (not built yet, so not in ctx's sites): the spike sites
    the two share, each p x (harvester + RATE x T) (two harvesters, one spike: the second piece's value)."""
    if ctx is None or mem.cheb(o, c) > 2:
        return 0.0
    env, bk = mem.env, mem.bk
    ours, theirs, resp = ctx["ours"], ctx["theirs"], ctx["resp"]
    out = 0.0
    nc = set(mem.nb8(c))
    for s in mem.nb8(o):
        if s not in nc or s == c or env[s] == E_WALL or env[s] == E_VOID or bk[s] != K_NONE or \
                mem.core_cheb(s, mem.core) <= 1:
            continue
        de = theirs.get(s)
        if de is None:
            continue
        depth = (de - ours.get(s, de)) / 2.0
        out += (1.0 if depth <= resp else resp / depth) * (ctx["hc"] + ctx["RT"])
    return out


def _shared(RT, nh, hl, cl, sc, mx):
    return sc + RT * (nh + len(cl - hl)) - mx


def expose_ti(mem, ctx, v, harv, lid):
    """Expected Ti a spike kills beyond one piece because a new piece on tile v (harvester when harv, else a conveyor of
    line lid) shares a spike site with our standing pieces: sum over the sites beside v of p x the shared-value rise."""
    if ctx is None or v not in ctx["near"]:
        return 0.0
    mk = (v, harv, lid)
    memo = ctx["memo"]
    if mk in memo:                      # chain_field asks the same tiles on every call while ctx lasts (10 rounds)
        return memo[mk]
    sites, RT = ctx["sites"], ctx["RT"]
    out = 0.0
    for s in mem.nb8(v):
        e = sites.get(s)
        if e is None:
            continue
        p, nh, hl, cl, sc, mx = e
        if nh == 0 and not cl and sc == 0:
            continue
        before = _shared(RT, nh, hl, cl, sc, mx)
        if harv:
            after = _shared(RT, nh + 1, hl | {lid}, cl, sc + ctx["hc"], max(mx, ctx["hc"] + RT))
        else:
            after = _shared(RT, nh, hl, cl | {lid}, sc + ctx["cc"], max(mx, ctx["cc"] + RT))
        out += p * max(0.0, after - before)
    memo[mk] = out
    return out


def chain_field(mem, cap=30, danger=None, lines=True, expo=None):
    """dist: dict tile -> conveyors needed from that tile to a receiver (0 = the tile is a receiver);
    face: dict tile -> card dir index its conveyor faces; cost: dict tile -> dist plus the price of the receiver it
    reaches. Receivers: the own core's tiles (price 0) and own conveyors on a line with spare room (price 2 per
    harvester already on that line). A core inlet takes one stack a round (income <= 10 x inlets: server 74 games, 0
    over; docs/decisions.md 2026-12-03), four harvesters fill it; v16 on varanger joined new ore to the nearest line,
    filled 4 inlets by r200 (39 Ti a round) and walled in its other 4 core sides with its own lines, 6 Ti ore left
    unbuilt with 33k in stock (experiments/2026-12-03-v16 ECON.none: every ore 'inf'). Top teams fill 7-8 inlets
    (64,480 on varanger). lines=False: the core's tiles only (econ.pick_ore relieve: a line of its own)."""
    W, H = mem.W, mem.H
    dist = {}
    face = {}
    cost = {}
    out = {}
    lid = {}                                    # tile -> line its chain joins (ECON.expose: same line shares nothing)
    buckets = {}
    if mem.core is not None:
        for j in mem.order(mem.core_tiles(mem.core)):   # seat-frame order: equal chains go symmetric
            dist[j] = 0
            cost[j] = 0
            out[j] = -1
            lid[j] = ("new",)                   # a chain to a core tile is a line of its own
            buckets.setdefault(0, []).append(j)
    conn = mem.connected()
    load, inlet = mem.loads()
    for c in (mem.order(mem.net) if lines else ()):
        d = mem.net[c]
        ld = load.get(inlet.get(c), 0)
        if c in conn and c not in mem.broken and ld < LINE_CAP and c not in dist:
            dist[c] = 0
            # a join that fills the line (LINE_CAP harvesters on it) is the last resort, after every route to a free
            # core tile within cap conveyors: a full line has no slot left for a pulse (econ.s_pulse) and its next
            # harvester only queues, while a free inlet is a line of its own. Local gotland / varanger / b076 v75
            # (experiments/2026-12-04-health/results.txt 1): our joins and lines closed 3-6 of 8 inlets.
            cost[c] = int(round(2 * ld)) if ld + 1 < LINE_CAP else cap   # buckets are whole steps
            dx, dy = CD[d]
            cx, cy = c % W + dx, c // W + dy
            out[c] = cy * W + cx if (0 <= cx < W and 0 <= cy < H) else -1
            lid[c] = inlet.get(c)
            buckets.setdefault(cost[c], []).append(c)
    k = 0
    top = 2 * cap + 3 * CLEAR_COST
    while k <= top:                     # exposure steps count against top too: the search stays as bounded as before
        lst = buckets.pop(k, None)
        if not lst:
            k += 1
            continue
        for u in lst:
            if cost.get(u) != k:
                continue
            du = dist[u]
            if du >= cap:
                continue
            ux, uy = u % W, u // W
            ou = out.get(u, -1)
            for d, dx, dy in mem.cd4:
                vx, vy = ux + dx, uy + dy
                if vx < 0 or vy < 0 or vx >= W or vy >= H:
                    continue
                v = vy * W + vx
                if v == ou or (v in cost and cost[v] <= k + 1):
                    continue
                if v in dist and dist[v] == 0:
                    continue
                if not chain_ok(mem, v, danger):
                    continue
                kv = k + 1 + (CLEAR_COST if mem.bk[v] in (K_SPIKE, K_BAR) else 0)
                if expo is not None:
                    # ECON.expose: a conveyor that shares a spike site with our other lines costs the expected Ti a
                    # spike there kills beyond one piece, in conveyor steps (a step = its price + the harvester one
                    # round later, RATE): expose_ti / (conveyor cost + RATE)
                    kv += int(round(expose_ti(mem, expo, v, False, lid.get(u)) / expo["step"]))
                if v in cost and cost[v] <= kv:
                    continue
                dist[v] = du + 1
                cost[v] = kv
                lid[v] = lid.get(u)
                face[v] = (d + 2) % 4          # v faces back toward u
                buckets.setdefault(kv, []).append(v)
        k += 1
    return dist, face, cost


def open_inlets(mem, block=(), skip=None):
    """The free core inlets (tiles beside the own core a new chain could still end on) whose region of chain tiles, not
    crossing `block`, touches unbuilt ore (other than `skip`) or unseen ground. An own harvester does not keep an
    inlet open: it already has a line, and an inlet that reaches only built ore takes no new harvester (health check
    2026-12-04: gotland A 6 of 8 inlets sealed, 20 Ti a round). A chain that leaves fewer of them shuts core sides off for good: our lines are walls to our own chains
    (chain_ok). Server varanger / local gotland v75 A r300: 2 inlets carrying 6 harvesters each, the other 6 inlets
    closed in by our own lines with 19-31 ore unreachable to r1000, 20 Ti a round against v75's 40 on 5 inlets
    (scratchpad h89/dbg_got_A.r26)."""
    if mem.core is None:
        return set()
    W, H = mem.W, mem.H
    env, bk = mem.env, mem.bk
    coreset = set(mem.core_tiles(mem.core))
    inl = []
    for c in coreset:
        for v, d in mem.nb4(c):
            if v not in coreset and v not in block and v not in inl and chain_ok(mem, v, None):
                inl.append(v)
    comp = {}
    out = set()
    for s0 in inl:
        if s0 in comp:
            continue
        comp[s0] = s0
        q = [s0]
        live = False
        while q:
            u = q.pop()
            if env[u] == E_UNK:
                live = True
            ux, uy = u % W, u // W
            for d, dx, dy in mem.cd4:
                vx, vy = ux + dx, uy + dy
                if vx < 0 or vy < 0 or vx >= W or vy >= H:
                    continue
                v = vy * W + vx
                if v in comp or v in block or v in coreset:
                    continue
                e = env[v]
                if e == E_TI or e == E_VOLT:
                    if v != skip and bk[v] == K_NONE:
                        live = True
                    continue
                if chain_ok(mem, v, None):
                    comp[v] = s0
                    q.append(v)
        if live:
            out.update(i for i in inl if comp.get(i) == s0)
    return out


def seals(mem, path, o):
    """True when building `path` (chain_path tiles) for ore o closes an inlet that is open now (open_inlets), the
    inlet the path itself ends on aside, and the inlets left (lines in use, open ones, this path's) are then fewer
    than our side's Ti ore (seen, and the unseen at the seen share) needs, LINE_CAP harvesters to an inlet. Without the second test local senja v75 A and B
    turned a first-30-rounds chain (24,10) from 8 conveyors to 12 and lost the core at r97 / r197 (won on Ti before)."""
    if not path:
        return False
    blk = {t for t, d in path}
    before = open_inlets(mem, (), o)
    after = open_inlets(mem, blk, o)
    if not (before - blk - after):
        return False
    load, inlet = mem.loads()
    have = len({i for i in inlet.values() if i is not None}) + len(after) + len(before & blk)
    # our side's Ti ore: the known tiles, and the unseen tiles on our side at the Ti share of the tiles seen
    ec = mem.enemy_core_guess()
    env, bk, bt, core = mem.env, mem.bk, mem.bt, mem.core
    nore = nti = seen = unk = 0
    for v in range(len(env)):
        e = env[v]
        ours = ec is None or mem.core_d2(v, core) <= mem.core_d2(v, ec)
        if e == E_UNK:
            unk += ours
            continue
        seen += 1
        if e == E_TI:
            nti += 1
            if ours and (bk[v] == K_NONE or (bk[v] == K_HARV and bt[v] == T_OWN)):
                nore += 1
    if ec is None:
        unk //= 2
    return have * LINE_CAP < nore + unk * nti / max(1, seen)


def ore_cost(mem, field, o):
    """Conveyors needed to bring ore tile o home, and the tile its chain starts on (None when a receiver touches o).
    Among chains the one of least cost (conveyors plus the receiver's price, chain_field) is taken."""
    dist, face, cost = field
    best, bc, start = INF, None, None
    W = mem.W
    for v, d in mem.nb4(o):
        if v in dist:
            dv = dist[v]
            if dv == 0:
                if mem.bk[v] == K_CORE:
                    return 0, None
                # an own conveyor touching o receives the harvester's stacks unless it faces o
                cd = mem.net.get(v)
                if cd is not None and mem.bk[v] == K_CONV:
                    dx, dy = CD[cd]
                    if (v % W + dx, v // W + dy) != (o % W, o // W):
                        return 0, None
                continue
            if bc is None or cost[v] < bc:
                best, bc, start = dv, cost[v], v
    return best, start


def chain_path(mem, field, v):
    """[(tile, dir)] from v toward its receiver, the tiles that still need a conveyor."""
    dist, face = field[0], field[1]
    W = mem.W
    out = []
    n = 0
    while v in dist and dist[v] > 0 and n < 60:
        d = face[v]
        out.append((v, d))
        dx, dy = CD[d]
        v = (v // W + dy) * W + (v % W + dx)
        n += 1
    return out
