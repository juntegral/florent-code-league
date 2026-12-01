"""Unit check of zguard._line_keep / _outlet_cut on a hand-made memory (v117).
  .venv/bin/python -I experiments/2026-12-01-v117-zone-guard-rollout/t_line117.py bots/v15"""
import sys
sys.path.insert(0, sys.argv[1])
import zguard
from mapmem import K_CONV, K_HARV


class Mem:
    pass


class B:
    pass


W = H = 12
m = Mem()
m.W, m.H = W, H
n = W * H
m.bkind = [0] * n
m.bteam = [0] * n
m.bdir = [0] * n
m.env = [1] * n
m.conv = set()
m.lost_cd = {}
DX = [0, 1, 0, -1]
DY = [-1, 0, 1, 0]


def step(i, d):
    x, y = i % W + DX[d], i // W + DY[d]
    if 0 <= x < W and 0 <= y < H:
        return y * W + x
    return -1


m.step = step
b = B()
b.mem, b.W, b.H = m, W, H
b.task = {"jobs": [("c", 5 * W + 8, 3), ("c", 5 * W + 7, 3)]}
# core at (2,2); a conveyor at (6,5) facing west (d=3) -> tip (5,5); harvester at (9,9) boxed in on three sides
v = 5 * W + 6
m.bkind[v], m.bteam[v], m.bdir[v] = K_CONV, 1, 3 + 1
m.conv.add(v)
h = 9 * W + 9
m.bkind[h], m.bteam[h] = K_HARV, 1
for (x, y) in ((10, 9), (9, 10), (9, 8)):
    m.env[y * W + x] = 2      # walls on three sides; (8,9) is the last outlet
m.lost_cd[7 * W + 7] = 1
keep = zguard._line_keep(b, (2, 2))
xy = sorted((i % W, i // W) for i in keep)
print("keep", xy)
assert (8, 5) in xy and (7, 5) in xy, "planned jobs"
assert (5, 5) in xy, "tip"
assert (7, 7) in xy, "lost conveyor"
assert (2, 1) in xy and (4, 2) in xy and (1, 3) in xy, "core entrances"
assert zguard._outlet_cut(b, 8, 9), "last outlet"
assert not zguard._outlet_cut(b, 8, 8), "not beside the harvester orthogonally"
m.env[10 * W + 9] = 1         # open a second outlet
assert not zguard._outlet_cut(b, 8, 9), "another outlet exists"
print("ok")
