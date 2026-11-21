#!/usr/bin/env python3
"""Review check 5 of docs/selection-argument-3.md (independent reviewer): map-file geometry the switches of 6.1 lean on,
for the ten non-sealed pool maps (harness/pool_split.json select + confirm; the score list is never read) and the map
bank (maps/bank/*.map26). No replay is read. Per map, for team A's core block (the map is symmetric):

  entr_floor   entrance tiles (the 8 orthogonal neighbours of the 2x2 block, comms.entrance_tiles) that are empty floor
               (ring.hold2 fills only floor: bots/v11/linedef.py:361-364 mem.env == 1)
  D model      bots/v11/strike.py travel(): Manhattan distance between the two core blocks' top-left tiles less 7, >= 5
  D walk       breadth-first walking distance (4 neighbours: builders move only N/E/S/W, doc:990; wall and void
               impassable, ore passable) from the tiles beside our block to the nearest tile within Chebyshev 7 of the
               enemy block (the rally ring, rally_dist 7, config.py:28) and, the model's own reading, within Manhattan 7;
               None when no walk exists
  stand32      empty or ore tiles outside our 4x4 block within r^2 32 of a tile of our block (where an enemy sentinel
               that hits our core can stand, doc:1090)

  python3 -I experiments/2026-11-21-selection-3/review/rv5_maps.py > experiments/2026-11-21-selection-3/review/rv5_maps.txt
"""
import collections
import glob
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "mapgen"))
import mapcodec as mc  # noqa: E402

SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
BAND = ("senja", "fano", "dovre", "hallands", "tjorn", "heimaey")


def cheb_block(p, c):
    return max(max(c[0] - p[0], 0, p[0] - (c[0] + 1)), max(c[1] - p[1], 0, p[1] - (c[1] + 1)))


def manh_block(p, c):
    return max(c[0] - p[0], 0, p[0] - (c[0] + 1)) + max(c[1] - p[1], 0, p[1] - (c[1] + 1))


def bfs(start, goal, W, H, t, b):
    dist = {p: 0 for p in start}
    q = collections.deque(start)
    while q:
        p = q.popleft()
        if goal(p):
            return dist[p]
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (p[0] + dx, p[1] + dy)
            if 0 <= n[0] < W and 0 <= n[1] < H and n not in dist and t(*n) not in (mc.WALL, mc.VOID) and cheb_block(n, b) > 0:
                dist[n] = dist[p] + 1
                q.append(n)
    return None


def geo(m):
    W, H = m["width"], m["height"]
    rows = m["rows"]
    cores = {t: (x, y) for t, x, y in m["cores"]}
    ts = sorted(cores)
    a, b = cores[ts[0]], cores[ts[1]]
    t = lambda x, y: rows[y][x]
    entr = [(a[0] + dx, a[1] + dy) for dx, dy in ((0, -1), (1, -1), (2, 0), (2, 1), (0, 2), (1, 2), (-1, 0), (-1, 1))]
    ef = sum(1 for x, y in entr if 0 <= x < W and 0 <= y < H and t(x, y) == mc.EMPTY)
    dm = max(5, abs(a[0] - b[0]) + abs(a[1] - b[1]) - 7)
    blk = set((a[0] + i, a[1] + j) for i in (0, 1) for j in (0, 1))
    start = [(x, y) for x in range(a[0] - 1, a[0] + 3) for y in range(a[1] - 1, a[1] + 3)
             if (x, y) not in blk and 0 <= x < W and 0 <= y < H and t(x, y) not in (mc.WALL, mc.VOID)]
    walk = bfs(start, lambda p: cheb_block(p, b) <= 7, W, H, t, b)
    walkm = bfs(start, lambda p: manh_block(p, b) <= 7, W, H, t, b)
    st = 0
    for x in range(W):
        for y in range(H):
            if cheb_block((x, y), a) <= 1 or t(x, y) in (mc.WALL, mc.VOID):
                continue
            if min((x - cx) ** 2 + (y - cy) ** 2 for cx, cy in blk) <= 32:
                st += 1
    return {"w": W, "h": H, "entr_floor": ef, "D": dm, "walk": walk, "walkm": walkm, "stand32": st, "pit": m["pit"] is not None,
            "eco": bool(m["game_mode"])}


def main():
    split = json.load(open(os.path.join(ROOT, "harness", "pool_split.json"), encoding="utf-8"))["split"]
    names = [n for ph in ("select", "confirm") for n in split[ph]]
    assert not (set(names) & SEALED)
    print("== non-sealed pool maps (select + confirm)")
    for n in names:
        g = geo(mc.read(os.path.join(ROOT, "maps", n + ".map26")))
        print("  %-9s %-5s %2dx%-2d eco %-5s pit %-5s | entrance floor %d/8 | D model %2d, D walk to Chebyshev-7 ring %s, to Manhattan-7 diamond %s | sentinel stands r2<=32 %3d" % (
            n, "band" if n in BAND else "other", g["w"], g["h"], g["eco"], g["pit"], g["entr_floor"], g["D"], g["walk"],
            g["walkm"], g["stand32"]))
    B = []
    for p in sorted(glob.glob(os.path.join(ROOT, "maps", "bank", "*.map26"))):
        try:
            B.append(geo(mc.read(p)))
        except Exception as e:      # a bank map the reviewer's reader cannot take
            print("  bank map skipped %s: %s" % (os.path.basename(p), e))
    C = [g for g in B if not g["eco"]]
    print("\n== map bank: %d maps (%d non-economy)" % (len(B), len(C)))
    print("  entrance floor tiles of 8: %s" % sorted(collections.Counter(g["entr_floor"] for g in C).items()))
    rat = [g["walkm"] / g["D"] for g in C if g["walkm"] and g["D"] > 5]
    print("  walk to the Manhattan-7 diamond / D model (D > 5): median %.2f, share > 1.2: %.2f, share > 1.5: %.2f, no walk: %d" % (
        statistics.median(rat), sum(1 for x in rat if x > 1.2) / len(rat), sum(1 for x in rat if x > 1.5) / len(rat),
        sum(1 for g in C if g["walkm"] is None)))
    print("  sentinel stands r2<=32: median %s, min %s, max %s" % (statistics.median(g["stand32"] for g in C), min(g["stand32"] for g in C),
                                                                max(g["stand32"] for g in C)))


if __name__ == "__main__":
    main()
