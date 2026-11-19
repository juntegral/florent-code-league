"""Breadth-first searches on the flat tile lists of MapMem."""
from collections import deque

from mapmem import K_CONV, K_SPLIT


def walk_bfs(mem, start, goals, tmpb):
    """Shortest walk from start to any tile in goals. Returns the list of tiles after start
    (empty when start is a goal) or None. Unknown tiles count as passable."""
    env = mem.env
    bk = mem.bkind
    nbrs = mem.nbrs
    prev = [-2] * mem.N
    prev[start] = -1
    dq = deque([start])
    while dq:
        u = dq.popleft()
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
                if k and k != K_CONV and k != K_SPLIT:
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
    nbrs = mem.nbrs
    N = mem.N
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
        if dist[s] < 0 and env[s] in (0, 1) and bk[s] == 0:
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
            if (e == 0 or e == 1) and bk[v] == 0:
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
