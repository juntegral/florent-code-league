"""Shared helpers for the v124 Clankers-raider decode (static walking BFS on the replay header, cells, our/their team)."""
import json
from collections import deque

N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def load(p):
    return json.load(open(p))


def games(path, minv=70, maps=None):
    """games.txt lines: gid seat result(1 = we won) ver map."""
    out = []
    for l in open(path):
        g, s, r, v, m = l.split()
        if int(v) < minv or (maps and m not in maps):
            continue
        out.append((g, s, int(r), int(v), m))
    return out


def passable(rows, x, y):
    return 0 <= y < len(rows) and 0 <= x < len(rows[0]) and rows[y][x] not in '15'


def bfs(rows, srcs):
    dist = {}
    q = deque()
    for s in srcs:
        dist[s] = 0
        q.append(s)
    while q:
        x, y = q.popleft()
        for dx, dy in N4:
            nx, ny = x + dx, y + dy
            if passable(rows, nx, ny) and (nx, ny) not in dist:
                dist[(nx, ny)] = dist[(x, y)] + 1
                q.append((nx, ny))
    return dist


def core_tiles(c):
    x, y = c
    return [(x + i, y + j) for i in (0, 1) for j in (0, 1)]


def cores(d):
    return {c['team']: tuple(c['pos']) for c in d['header']['cores']}


def ring(rows, core):
    """Walkable tiles next to the core's 2x2 (the BFS sources)."""
    out = []
    for x, y in core_tiles(core):
        for dx, dy in N4:
            q = (x + dx, y + dy)
            if q not in core_tiles(core) and passable(rows, *q):
                out.append(q)
    return out or core_tiles(core)


def cheb_core(core, x, y):
    return min(max(abs(x - a), abs(y - b)) for a, b in core_tiles(core))


def width(rows, x, y):
    """Walkable orthogonal neighbours of a tile (2 = a corridor tile)."""
    return sum(1 for dx, dy in N4 if passable(rows, x + dx, y + dy))
