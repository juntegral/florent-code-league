"""Searches on Mem: walking (cardinal steps) and the conveyor field (docs/build-v16-2026-12-02.md 2.2).

walk(): breadth-first over tiles a builder can stand on; unknown tiles count as open; tiles next to a known enemy spike
are left out while another walk exists (the spike's 8-tile reach, docs/florent-docs.md "Spike").
chain_field(): multi-source breadth-first from every receiver (own conveyors, the own core) outward over tiles a conveyor
can be built on; each tile gets the direction its conveyor would face (toward the receiver it came from)."""
from collections import deque

from const import CD, E_TI, E_VOLT, E_VOID, E_WALL, K_CONV, K_CORE, K_MINE, K_NONE, T_OWN

INF = 9999


def walk(mem, start, goals, avoid=None, limit=4000, danger=None):
    """First cardinal direction index of a shortest walk from start to any goal, and its length; None if none.
    goals: set of tiles. avoid: tiles treated as blocked (not the goals)."""
    if start in goals:
        return (-1, 0)
    res = _walk(mem, start, goals, avoid, limit, danger)
    if res is None and danger:
        res = _walk(mem, start, goals, avoid, limit, None)
    return res


def _walk(mem, start, goals, avoid, limit, danger):
    W, H, N = mem.W, mem.H, mem.N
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
        for d in range(4):
            dx, dy = CD[d]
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
        for dx, dy in CD:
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


def chain_ok(mem, v, danger):
    e = mem.env[v]
    if e == E_WALL or e == E_VOID or e == E_TI or e == E_VOLT:
        return False
    k = mem.bk[v]
    if not (k == K_NONE or (mem.bt[v] == T_OWN and (k == K_MINE or (k == K_CONV and v not in mem.connected())))):
        return False
    if danger is not None and v in danger:
        return False
    return True


def chain_field(mem, cap=30, danger=None):
    """dist: dict tile -> conveyors needed from that tile to a receiver (0 = the tile is a receiver);
    face: dict tile -> card dir index its conveyor faces. Receivers: own conveyors and the own core's tiles."""
    W, H = mem.W, mem.H
    bk, bt, bdir = mem.bk, mem.bt, mem.bdir
    dist = {}
    face = {}
    out = {}
    dq = deque()
    if mem.core is not None:
        for j in mem.core_tiles(mem.core):
            dist[j] = 0
            out[j] = -1
            dq.append(j)
    conn = mem.connected()
    load, inlet = mem.loads()
    for c, d in mem.net.items():
        if c in conn and c not in mem.broken and load.get(inlet.get(c), 0) < 4:
            dist[c] = 0
            dx, dy = CD[d]
            cx, cy = c % W + dx, c // W + dy
            out[c] = cy * W + cx if (0 <= cx < W and 0 <= cy < H) else -1
            dq.append(c)
    while dq:
        u = dq.popleft()
        du = dist[u]
        if du >= cap:
            continue
        ux, uy = u % W, u // W
        ou = out.get(u, -1)
        for d in range(4):
            dx, dy = CD[d]
            vx, vy = ux + dx, uy + dy
            if vx < 0 or vy < 0 or vx >= W or vy >= H:
                continue
            v = vy * W + vx
            if v in dist or v == ou:
                continue
            if not chain_ok(mem, v, danger):
                continue
            dist[v] = du + 1
            face[v] = (d + 2) % 4          # v faces back toward u
            dq.append(v)
    return dist, face


def ore_cost(mem, field, o):
    """Conveyors needed to bring ore tile o home, and the tile its chain starts on (None when a receiver touches o)."""
    dist, face = field
    best, start = INF, None
    W = mem.W
    for v, d in mem.nb4(o):
        if v in dist:
            dv = dist[v]
            if dv == 0:
                if mem.bk[v] == K_CORE:
                    return 0, None
                # an own conveyor touching o receives the harvester's stacks unless it faces o
                cd = mem.net.get(v)
                if cd is not None and mem.bk[v] == K_CONV and v in dist and dist[v] == 0:
                    dx, dy = CD[cd]
                    if (v % W + dx, v // W + dy) != (o % W, o // W):
                        return 0, None
                continue
            if dv < best:
                best, start = dv, v
    return best, start


def chain_path(mem, field, v):
    """[(tile, dir)] from v toward its receiver, the tiles that still need a conveyor."""
    dist, face = field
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
