import json
from collections import deque


def load(p):
    return json.load(open(p))


def passable(rows, x, y):
    return 0 <= y < len(rows) and 0 <= x < len(rows[0]) and rows[y][x] != '1'


def bfs(rows, srcs):
    dist = {}
    q = deque()
    for s in srcs:
        dist[s] = 0
        q.append(s)
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if passable(rows, nx, ny) and (nx, ny) not in dist:
                dist[(nx, ny)] = dist[(x, y)] + 1
                q.append((nx, ny))
    return dist


def core_tiles(c):
    x, y = c
    return [(x + i, y + j) for i in (0, 1) for j in (0, 1)]


def adj_dist(dist, p):
    """distance to stand next to (8-neighbourhood) tile p (to build on it)."""
    best = None
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            q = (p[0] + dx, p[1] + dy)
            if q in dist and (best is None or dist[q] < best):
                best = dist[q]
    return best


def ores(rows, kind='2'):
    return [(x, y) for y in range(len(rows)) for x in range(len(rows[0])) if rows[y][x] == kind]
