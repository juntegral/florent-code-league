"""Searches on the flat tile lists of MapMem: walking (plain, or with danger costs) and conveyor chains."""
import heapq
from collections import deque

from mapmem import K_CONV, K_MINE, K_SPLIT


# nav.launcher (argument 12 12.10 C3-3): the branches of Builder.turn that may take a forced walk beside a known enemy
# launcher (a mandatory job); the optional ones (raid, pass, explore, sweep, guard, and any other name) get no walk
LAU_FORCED_OK = ("task", "defend", "emergency", "ld", "hold", "squad", "pulse", "tiebreak", "site")


def walk_bfs(mem, start, goals, tmpb, br=None):
    """Shortest walk from start to any tile in goals. Returns the list of tiles after start
    (empty when start is a goal) or None. Unknown tiles count as passable. Found (enemy) mines are blocked; my own mines
    are passable (R-MIN-05, argument 11 12.3; none exist unless chain.ring "mine" laid them).
    With danger costs known (enemy turrets) the walk is the cheapest one (Dial's buckets, costs 1 + danger).
    c3.narrow: tiles in reach of a known enemy spike (mem.blocked) are left out while another walk exists; the start and
    the goals themselves are never left out.
    nav.launcher (mem.lau_adj, empty when off): when the walk above steps on a launcher-adjacent tile (not the start, not a
    goal), the walk without them is taken (first with c3.narrow's tiles left out too, then without); with none, the walk
    above is the forced walk, taken only when br is a mandatory branch (LAU_FORCED_OK) or None (a plan's estimate, not a
    step: dec_claim, dec_line, defend), else None. mem.lau_last says which: None, ("avoid", t), ("forced", t),
    ("refuse", t), t the first launcher-adjacent tile of the walk above."""
    path = _walk_base(mem, start, goals, tmpb)
    la = mem.lau_adj
    if not la:
        return path
    mem.lau_last = None
    if path is None:
        return None
    hit = None
    for v in path:
        if v in la and v not in goals:
            hit = v
            break
    if hit is None:
        return path
    ex = (la - set(goals)) - {start}
    if mem.blocked:
        bl = (mem.blocked - set(goals)) - {start}
        if bl:
            alt = _walk(mem, start, goals, set(tmpb) | bl | ex)
            if alt is not None:
                mem.lau_last = ("avoid", hit)
                return alt
    alt = _walk(mem, start, goals, set(tmpb) | ex)
    if alt is not None:
        mem.lau_last = ("avoid", hit)
        return alt
    if br is not None and br not in LAU_FORCED_OK:
        mem.lau_last = ("refuse", hit)
        return None
    mem.lau_last = ("forced", hit)
    return path


def _walk_base(mem, start, goals, tmpb):
    """walk_bfs of the base (before nav.launcher): c3.narrow's walk, then the plain one."""
    if mem.blocked:
        bl = (mem.blocked - set(goals)) - {start}
        if bl:
            path = _walk(mem, start, goals, set(tmpb) | bl)
            if path is not None:
                return path
    return _walk(mem, start, goals, tmpb)


def _walk(mem, start, goals, tmpb):
    if mem.walk_cut:
        return None                 # cpu.hard_us: an earlier walk of this go_inner stopped at the limit
    if mem.mines:
        tmpb = set(tmpb) | mem.mines
    if mem.danger is not None:
        return walk_cost(mem, start, goals, tmpb)
    env = mem.env
    bk = mem.bkind
    bt = mem.bteam
    nbrs = mem.nbrs
    prev = [-2] * mem.N
    prev[start] = -1
    dq = deque([start])
    clock = mem.walk_clock
    n = 0
    while dq:
        u = dq.popleft()
        if clock is not None:
            n += 1
            if not n & 63 and clock() > mem.walk_limit:
                mem.walk_cut = True     # cpu.hard_us (v65): the turn is past the limit; go_inner steps the simple way
                return None
        if u in goals:
            path = []
            while u != start:
                path.append(u)
                u = prev[u]
            path.reverse()
            return path
        for v, d in nbrs(u):
            if prev[v] == -2:
                e = env[v]
                if e == 2 or e == 5:
                    continue
                k = bk[v]
                if k and k != K_CONV and k != K_SPLIT and not (k == K_MINE and bt[v] == 1):
                    continue
                if v in tmpb:
                    continue
                prev[v] = u
                dq.append(v)
    return None


def chain_bfs(mem, sources, goals, rng, ties):
    """Multi-source search for a conveyor path.
    sources: list of (tile, dir index the conveyor on that tile must face).
    goals: set of tiles at which the search may end (tiles next to the ore).
    Returns [(tile, outdir), ...] from the goal end (p0) to the receiver end (pm), or None.
    Among shortest paths the one with fewer unknown tiles wins, then random order."""
    env = mem.env
    bk = mem.bkind
    bt = mem.bteam              # my own mine is a free tile for a chain (do_task destroys it and builds, R-MIN-09)
    nbrs = mem.nbrs
    N = mem.N
    mines = mem.mines
    reuse = mem.reuse           # regrow.reuse (v46): my dead conveyors a plan may lay over (empty with it off)
    if mines:
        goals = set(g for g in goals if g not in mines)
    dist = [-1] * N
    par = [-1] * N
    unk = [0] * N
    outd = [0] * N
    dq = deque()
    rot = 0
    if ties:
        sources = list(sources)
        rng.shuffle(sources)
        rot = rng.randrange(4)
    for s, dr in sources:
        if dist[s] < 0 and env[s] in (0, 1) and (bk[s] == 0 or (bk[s] == K_MINE and bt[s] == 1) or s in reuse) and s not in mines:
            dist[s] = 0
            unk[s] = 1 if env[s] == 0 else 0
            outd[s] = dr
            dq.append(s)
    best = None
    best_d = -1
    while dq:
        u = dq.popleft()
        if best is not None and dist[u] > best_d:
            break
        if u in goals:
            if best is None:
                best = u
                best_d = dist[u]
            elif unk[u] < unk[best]:
                best = u
        nb = nbrs(u)
        if rot:
            k = rot % len(nb)
            nb = nb[k:] + nb[:k]
        for v, d in nb:
            e = env[v]
            if (e == 0 or e == 1) and (bk[v] == 0 or (bk[v] == K_MINE and bt[v] == 1) or v in reuse) and v not in mines:
                nu = unk[u] + (1 if e == 0 else 0)
                if dist[v] < 0:
                    dist[v] = dist[u] + 1
                    par[v] = u
                    unk[v] = nu
                    outd[v] = (d + 2) % 4
                    dq.append(v)
                elif dist[v] == dist[u] + 1 and nu < unk[v]:
                    par[v] = u
                    unk[v] = nu
                    outd[v] = (d + 2) % 4
    if best is None:
        return None
    path = []
    u = best
    while u != -1:
        path.append((u, outd[u]))
        u = par[u]
    return path


def chain_risk(mem, sources, goals, risk, w):
    """chain.path = risk (dec_claim.path_risk; hypotheses 2026-11-25 A2): the cheapest conveyor path where a tile costs 1
    and a tile whose bit is set in the mask `risk` costs 1 + w (Dijkstra on (cost, unknown tiles, order pushed): no
    random tie-break, so no draw of the builder's generator). Same sources, goals, blocked tiles and result form as
    chain_bfs: [(tile, outdir), ...] from the goal end to the receiver end, or None."""
    env = mem.env
    bk = mem.bkind
    bt = mem.bteam              # my own mine is a free tile for a chain (do_task destroys it and builds, R-MIN-09)
    nbrs = mem.nbrs
    N = mem.N
    mines = mem.mines
    reuse = mem.reuse           # regrow.reuse (v46): my dead conveyors a plan may lay over (empty with it off)
    if mines:
        goals = set(g for g in goals if g not in mines)
    dist = [-1] * N
    par = [-1] * N
    unk = [0] * N
    outd = [0] * N
    done = bytearray(N)
    hp = []
    k = 0
    for s, dr in sources:
        if dist[s] < 0 and env[s] in (0, 1) and (bk[s] == 0 or (bk[s] == K_MINE and bt[s] == 1) or s in reuse) and s not in mines:
            c = 1 + (w if (risk >> s) & 1 else 0)
            dist[s] = c
            unk[s] = 1 if env[s] == 0 else 0
            outd[s] = dr
            heapq.heappush(hp, (c, unk[s], k, s))
            k += 1
    while hp:
        c, u_unk, _, u = heapq.heappop(hp)
        if done[u] or c != dist[u] or u_unk != unk[u]:
            continue
        done[u] = 1
        if u in goals:
            path = []
            while u != -1:
                path.append((u, outd[u]))
                u = par[u]
            return path
        for v, d in nbrs(u):
            if done[v]:
                continue
            e = env[v]
            if (e == 0 or e == 1) and (bk[v] == 0 or (bk[v] == K_MINE and bt[v] == 1) or v in reuse) and v not in mines:
                nc = c + 1 + (w if (risk >> v) & 1 else 0)
                nu = u_unk + (1 if e == 0 else 0)
                if dist[v] < 0 or nc < dist[v] or (nc == dist[v] and nu < unk[v]):
                    dist[v] = nc
                    unk[v] = nu
                    par[v] = u
                    outd[v] = (d + 2) % 4
                    heapq.heappush(hp, (nc, nu, k, v))
                    k += 1
    return None


def chain_cost(mem, sources, goals, extra):
    """chain.shield (docs/trunk-line-design-2026-12-01.md 4): the cheapest conveyor path where a tile costs
    1 + extra.get(tile, 0) (extra: tile -> small non-negative int). Dijkstra on (cost, unknown tiles, order pushed), no
    random tie-break. Same sources, goals, blocked tiles and result form as chain_bfs / chain_risk."""
    env = mem.env
    bk = mem.bkind
    bt = mem.bteam
    nbrs = mem.nbrs
    N = mem.N
    mines = mem.mines
    reuse = mem.reuse
    if mines:
        goals = set(g for g in goals if g not in mines)
    dist = [-1] * N
    par = [-1] * N
    unk = [0] * N
    outd = [0] * N
    done = bytearray(N)
    hp = []
    k = 0
    for s, dr in sources:
        if dist[s] < 0 and env[s] in (0, 1) and (bk[s] == 0 or (bk[s] == K_MINE and bt[s] == 1) or s in reuse) and s not in mines:
            c = 1 + extra.get(s, 0)
            dist[s] = c
            unk[s] = 1 if env[s] == 0 else 0
            outd[s] = dr
            heapq.heappush(hp, (c, unk[s], k, s))
            k += 1
    while hp:
        c, u_unk, _, u = heapq.heappop(hp)
        if done[u] or c != dist[u] or u_unk != unk[u]:
            continue
        done[u] = 1
        if u in goals:
            path = []
            while u != -1:
                path.append((u, outd[u]))
                u = par[u]
            return path
        for v, d in nbrs(u):
            if done[v]:
                continue
            e = env[v]
            if (e == 0 or e == 1) and (bk[v] == 0 or (bk[v] == K_MINE and bt[v] == 1) or v in reuse) and v not in mines:
                nc = c + 1 + extra.get(v, 0)
                nu = u_unk + (1 if e == 0 else 0)
                if dist[v] < 0 or nc < dist[v] or (nc == dist[v] and nu < unk[v]):
                    dist[v] = nc
                    unk[v] = nu
                    par[v] = u
                    outd[v] = (d + 2) % 4
                    heapq.heappush(hp, (nc, nu, k, v))
                    k += 1
    return None


def walk_cost(mem, start, goals, tmpb):
    env = mem.env
    bk = mem.bkind
    bt = mem.bteam
    nbrs = mem.nbrs
    dg = mem.danger
    N = mem.N
    dist = [-1] * N
    prev = [-2] * N
    done = bytearray(N)
    dist[start] = 0
    prev[start] = -1
    buckets = [[start]]
    c = 0
    clock = mem.walk_clock
    while c < len(buckets):
        if clock is not None and clock() > mem.walk_limit:
            mem.walk_cut = True         # cpu.hard_us (v65): checked at every cost level; go_inner steps the simple way
            return None
        bucket = buckets[c]
        while bucket:
            u = bucket.pop()
            if done[u] or dist[u] != c:
                continue
            done[u] = 1
            if u in goals:
                path = []
                while u != start:
                    path.append(u)
                    u = prev[u]
                path.reverse()
                return path
            for v, d in nbrs(u):
                if done[v]:
                    continue
                e = env[v]
                if e == 2 or e == 5:
                    continue
                k = bk[v]
                if k and k != K_CONV and k != K_SPLIT and not (k == K_MINE and bt[v] == 1):
                    continue
                if v in tmpb:
                    continue
                nd = c + 1 + dg[v]
                if dist[v] < 0 or nd < dist[v]:
                    dist[v] = nd
                    prev[v] = u
                    while len(buckets) <= nd:
                        buckets.append([])
                    buckets[nd].append(v)
        c += 1
    return None
