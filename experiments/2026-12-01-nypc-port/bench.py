import time, random
from collections import deque
W = H = 35
N = W * H
random.seed(1)
wall = [random.random() < 0.15 for _ in range(N)]
nb = []
for i in range(N):
    x, y = i % W, i // W
    l = []
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        a, b = x + dx, y + dy
        if 0 <= a < W and 0 <= b < H:
            l.append(b * W + a)
    nb.append(tuple(l))


def bfs_list(srcs, cx, cy, R):
    d = [-1] * N
    q = deque()
    for s in srcs:
        d[s] = 0
        q.append(s)
    x0, x1, y0, y1 = cx - R, cx + R, cy - R, cy + R
    while q:
        u = q.popleft()
        du = d[u] + 1
        for v in nb[u]:
            if d[v] >= 0 or wall[v]:
                continue
            vx = v % W
            vy = v // W
            if vx < x0 or vx > x1 or vy < y0 or vy > y1:
                continue
            d[v] = du
            q.append(v)
    return d


for R in (6, 8, 10, 40):
    t = time.perf_counter()
    for _ in range(200):
        bfs_list([17 * W + 17, 17 * W + 20], 17, 17, R)
    b = (time.perf_counter() - t) / 200 * 1e6
    print("R", R, "list us %.0f" % b)
