"""raid_deadbar and raid_bar on hand-made boards (no engine run: a real Mem, a stub controller that records the calls).
The raider stands at (5, 5), the enemy core guess is (5, 1) (its ring: Chebyshev 1), our core (0, 9). The barrier price
is stubbed at 10 Ti (raid_bar_price; the real one is wallsite._wl_price, run in the local games).
  .venv/bin/python -I experiments/2026-12-04-raidbar/test_deadbar.py"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "bots", "v16"))
from const import *  # noqa: E402,F401,F403
import mem as memmod  # noqa: E402
from raid import RaidMixin  # noqa: E402


class CT:
    def __init__(self, ti=100):
        self.calls = []
        self.ti = ti

    def get_map_width(self):
        return 12

    def get_map_height(self):
        return 12

    def get_team(self):
        return 0

    def get_entity_type(self):
        return None

    def get_global_resources(self):
        return self.ti

    def get_barrier_cost(self):
        return 3

    def get_current_round(self):
        return 100

    def can_build_barrier(self, p):
        return True

    def build_barrier(self, p):
        self.calls.append(("barrier", p.x, p.y))


class R(RaidMixin):
    def __init__(self, m):
        self.mem = m
        self.marks = []
        self.rj = None
        self.danger = set()
        self.went = None

    def mark(self, ct, tag, *a):
        self.marks.append((tag,) + a)

    def adjacent(self, a, b):
        return self.mem.man(a, b) == 1

    def raid_bar_price(self, ct, r):
        return 10

    def stand_tiles(self, t):
        return {v for v, d in self.mem.nb4(t) if self.mem.walkable(v)}

    def go(self, ct, goals):
        self.went = sorted(self.mem.xy(g) for g in goals)
        return True


def case(name, dead, spike=(6, 3), kind="c", walls=(), ti=100, keep=20, walk=False, belt=None, bar=False, at=(5, 5)):
    ct = CT(ti)
    m = memmod.Mem(ct)
    m.core = m.idx(0, 9)
    for i in range(m.N):
        m.env[i] = E_EMPTY
    for w in walls:
        m.env[m.idx(*w)] = E_WALL
    here = m.idx(*at)
    rr = R(m)
    if spike is not None:
        s = m.idx(*spike)
        m.bk[s], m.bt[s] = K_SPIKE, T_OWN
        rr.rsp = {s: [90, 100]}
    if dead is not None:
        m.lg.ecut[m.idx(*dead)] = [kind, 95, 100, 0]
    if belt is not None:
        b = m.idx(*belt)
        m.bk[b], m.bt[b], m.bdir[b] = K_CONV, T_ENEMY, 1
    if bar:
        out = rr.raid_bar(ct, here, (5, 1), keep, set())
    else:
        out = rr.raid_deadbar(ct, 100, here, (5, 1), keep, set(), walk)
    print("%-44s -> ret=%s calls=%s went=%s marks=%s" % (name, out, ct.calls, rr.went, rr.marks))


case("dead belt N of raider, beside our spike", (5, 4))
case("same, only open side is that tile -> none", (5, 4), walls=((6, 5), (4, 5), (5, 6)))
case("same, Ti below barrier + keep -> none", (5, 4), ti=22)
case("dead harvester (kind h) -> none", (5, 4), kind="h")
case("dead belt not beside a raid spike -> none", (5, 4), spike=(9, 9))
case("dead belt on ring (4,2), not adjacent, walk", (4, 2), spike=(5, 3), walk=True)
case("dead belt on ring (4,2), not adjacent, no walk", (4, 2), spike=(5, 3))
case("raid_bar at (4,4): plain ring tile", None, spike=None, bar=True, at=(4, 4))
case("raid_bar at (4,4): inlet (4,3) fed by belt (3,3)", None, spike=None, bar=True, at=(4, 4), belt=(3, 3))
case("raid_bar at (4,3), two sides open -> bar (4,2)", None, spike=None, bar=True, at=(4, 3), walls=((3, 3), (4, 4)))
case("raid_bar at (4,3), only (4,2) open -> none", None, spike=None, bar=True, at=(4, 3), walls=((3, 3), (4, 4), (5, 3)))
