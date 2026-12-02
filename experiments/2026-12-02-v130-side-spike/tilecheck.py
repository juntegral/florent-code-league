#!/usr/bin/env python3
"""The side.spike tile rule on the user's example and on the hallands B trace (docs/build-v130-side-spike-2026-12-02.md
2.2), without a game: a stand-in builder / map memory over the real map file, sidespike._tile and sidespike.uncovered.
  /home/user/florent-code-league/.venv/bin/python -I tilecheck.py BOTDIR"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.abspath(sys.argv[1]))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-01-v103-siege-rollout"))
import run103  # noqa: E402
from fcode import EntityType  # noqa: E402
import sidespike  # noqa: E402

ENV = {0: 1, 1: 2, 2: 3, 4: 4, 5: 5}     # map file tile -> MapMem env code (ENV_EMPTY 1, WALL 2, TI 3, VOLT 4, VOID 5)


class Mem:
    def __init__(self, m):
        w, h, rows, _ = run103.board(run103.mapcodec.read("/home/user/florent-code-league/maps/%s.map26" % m))
        self.W, self.H = w, h
        self.env = [ENV.get(rows[y][x], 2) for y in range(h) for x in range(w)]
        self.bkind = [0] * (w * h)
        self.bteam = [0] * (w * h)
        self.myturrets = {}
        self.eturrets = {}
        self.mines = set()
        self.lau_adj = set()
        self.en = None
        self.lost_cd = {}
        self.conv = []
        self.bdir = [0] * (w * h)
        self.stats = {}

    def nbrs(self, g):
        x, y = g % self.W, g // self.W
        out = []
        for d, (dx, dy) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
            if 0 <= x + dx < self.W and 0 <= y + dy < self.H:
                out.append(((y + dy) * self.W + x + dx, d))
        return out

    def enemy_guess(self, c):
        return self.en


class Bot:
    def __init__(self, m, core, en):
        self.mem = Mem(m)
        self.mem.en = en
        self.W, self.H = self.mem.W, self.mem.H
        self.core = core
        self.task = None
        self.stats = {}

    def core_xy(self):
        return self.core

    def standable(self, v):
        return self.mem.env[v] not in (2, 5) and self.mem.bkind[v] in (0, 2, 3)


def case(name, m, core, en, B, S, mine=(), here=None):
    b = Bot(m, core, en)
    W = b.W
    g = S[1] * W + S[0]
    b.mem.eturrets[g] = (EntityType.SPIKE, None)
    b.mem.bkind[g] = 6
    for t in mine:
        b.mem.myturrets[t[1] * W + t[0]] = EntityType.SPIKE
        b.mem.bkind[t[1] * W + t[0]] = 6
    sp = [g]
    t = sidespike._tile(b, B, S, sp, set(), here or B)
    if t is None:
        print(name, "no tile")
        return
    T = (t[0] % W, t[0] // W)
    print("%s: B=%s S=%s my spikes %s -> T=%s stands=%s heal tiles of S uncovered after: %s" % (
        name, B, S, list(mine), T, sorted((v % W, v // W) for v in t[1]), sidespike.uncovered(b, S, T)))
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            x, y = B[0] + dx, B[1] + dy
            if (dx or dy) and (x, y) != S and max(abs(x - S[0]), abs(y - S[1])) <= 1:
                print("    candidate %s uncovered %d" % ((x, y), len(sidespike.uncovered(b, S, (x, y)))))


case("sognefjord A user example", "sognefjord", (2, 11), (32, 11), (8, 9), (7, 9), here=(9, 10))
case("sognefjord A (8,10) post", "sognefjord", (2, 11), (32, 11), (8, 10), (7, 9), here=(9, 10))
case("hallands B r45 first", "hallands", (28, 28), (1, 1), (23, 24), (23, 25), here=(26, 25))
case("hallands B r47 far side", "hallands", (28, 28), (1, 1), (24, 25), (23, 25), mine=((22, 24),), here=(25, 25))
case("tjorn A (8,10)/(8,9)", "tjorn", (3, 13), (17, 13), (8, 10), (8, 9), here=(6, 11))
