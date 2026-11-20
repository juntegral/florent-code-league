#!/usr/bin/env python3
"""plan.md 근거: 풀의 봉하지 않은 전투 맵마다, A 코어에서 볼티움 광석까지의 걸음 거리(벽을 피한 4방향 BFS, 코어 옆 칸에서 광석 옆 칸까지)
와 그 광석이 bots/v4d/builder.py:625-630의 'far' 규칙(광석이 내 코어보다 적 코어에 맨해튼으로 가까움 -> max_chain_far 12)에 걸리는지,
그리고 가장 가까운 티타늄 광석까지의 거리. 맵 파일만 읽는다(리플레이, 봉한 채점 맵은 읽지 않는다).
Usage: python3 -I experiments/2026-11-20-band-anatomy/plan_volt_dist.py"""
import json
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "mapgen"))
import mapcodec as mc  # noqa: E402

split = json.load(open(os.path.join(ROOT, "harness", "pool_split.json"), encoding="utf-8"))["split"]
names = [n for ph in ("select", "confirm") for n in split[ph]]      # never the "score" maps
for name in names:
    m = mc.read(os.path.join(ROOT, "maps", name + ".map26"))
    if m["game_mode"]:
        print("%-9s economy map (strike off, bots/v4d/strike.py:27)" % name)
        continue
    W, H = m["width"], m["height"]
    rows = m["rows"]
    cores = {t: (x, y) for t, x, y in m["cores"]}
    a, e = cores[0], cores[1]
    fp = set((a[0] + dx, a[1] + dy) for dx in (0, 1) for dy in (0, 1))
    efp = set((e[0] + dx, e[1] + dy) for dx in (0, 1) for dy in (0, 1))
    dist = {}
    dq = deque()
    for (x, y) in fp:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p = (x + dx, y + dy)
            if p in fp or not (0 <= p[0] < W and 0 <= p[1] < H) or rows[p[1]][p[0]] == mc.WALL:
                continue
            if p not in dist:
                dist[p] = 1
                dq.append(p)
    while dq:
        u = dq.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p = (u[0] + dx, u[1] + dy)
            if p in dist or p in fp or p in efp or not (0 <= p[0] < W and 0 <= p[1] < H):
                continue
            if rows[p[1]][p[0]] in (mc.WALL, mc.TI, mc.VOLT):
                continue                       # a chain does not run over ore or walls
            dist[p] = dist[u] + 1
            dq.append(p)

    def chain_len(x, y):
        ds = [dist[(x + dx, y + dy)] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + dx, y + dy) in dist]
        return min(ds) if ds else None

    out = {"volt": [], "ti": []}
    for y in range(H):
        for x in range(W):
            t = rows[y][x]
            if t not in (mc.TI, mc.VOLT):
                continue
            far = abs(x - a[0]) + abs(y - a[1]) > abs(x - e[0]) + abs(y - e[1])
            out["volt" if t == mc.VOLT else "ti"].append((chain_len(x, y), (x, y), "far" if far else "near"))
    for k in out:
        out[k].sort(key=lambda z: (z[0] is None, z[0]))
    v = out["volt"]
    near = [z for z in v if z[2] == "near"]
    print("%-9s %dx%d coreA=%s  volt tiles %d (near side %d): chain tiles to the 2 nearest = %s | nearest 3 Ti = %s" % (
        name, W, H, a, len(v), len(near), [(z[0], z[1], z[2]) for z in v[:2]], [z[0] for z in out["ti"][:3]]))
