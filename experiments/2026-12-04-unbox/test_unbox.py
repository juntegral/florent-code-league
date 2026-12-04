"""raid_unbox on hand-made boxes (no engine run: a real Mem, a stub controller that records the calls). Each case puts
the raider at (5, 5) on the enemy half (our core (0, 0), the enemy core (8, 8)) with the 4 sides set, and prints the
call raid_unbox made and the marks.
  .venv/bin/python -I experiments/2026-12-04-unbox/test_unbox.py"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "bots", "v16"))
from const import *  # noqa: E402,F401,F403
import mem as memmod  # noqa: E402
from raid import RaidMixin  # noqa: E402


class P:
    def __init__(self, x, y):
        self.x, self.y = x, y


class CT:
    def __init__(self, ti=100, hp=40):
        self.calls = []
        self.ti, self.hp = ti, hp
        self.act = True
        self.hps = {}                     # building id -> hp (30 = barrier / harvester max HP otherwise)

    def get_map_width(self):
        return 12

    def get_map_height(self):
        return 12

    def get_team(self):
        return 0

    def get_entity_type(self):
        return None

    def get_pit(self):
        return None

    def can_destroy(self, p):
        return True

    def destroy(self, p):
        self.calls.append(("destroy", p.x, p.y))

    def can_act(self):
        return self.act

    def get_global_resources(self):
        return self.ti

    def can_fire(self, p):
        return True

    def fire(self, p):
        self.calls.append(("fire", p.x, p.y))

    def get_barrier_cost(self):
        return 3

    def get_launcher_cost(self):
        return 20

    def get_spike_cost(self):
        return 20

    def get_builder_bot_cost(self):
        return 30

    def get_hp(self, i):
        return self.hp if i == 1 else self.hps.get(i, 30)

    def get_id(self):
        return 1

    def can_move(self, d):
        return True

    def move(self, d):
        self.calls.append(("move", str(d).split(".")[-1]))

    def self_destruct(self):
        self.calls.append(("self_destruct",))


class R(RaidMixin):
    def __init__(self, m):
        self.mem = m
        self.marks = []
        self.rj = None

    def mark(self, ct, tag, *a):
        self.marks.append((tag,) + a)

    def adjacent(self, a, b):
        return self.mem.man(a, b) == 1

    def reserve(self, ct, r):
        return 0

    def raid_prey(self, t):
        return 0


def case(name, sides, emine=(), eturret=None, ti=100, hp=40, hold=None, rounds=(10,)):
    ct = CT(ti, hp)
    m = memmod.Mem(ct)
    m.core = (0, 0)
    for i in range(m.N):
        m.env[i] = E_EMPTY
    here = m.idx(5, 5)
    nb = [here - m.W, here + 1, here + m.W, here - 1]          # N E S W
    for v, s in zip(nb, sides):
        if s is None:
            continue
        if s == "wall":
            m.env[v] = E_WALL
        elif s == "bot":
            m.ebot[v] = 99
        elif s == "emine":
            m.emine[v] = 0
            m.bk[v], m.bt[v] = K_MINE, T_ENEMY
        else:
            team, kind = s.split("_")
            m.bk[v] = {"bar": K_BAR, "spike": K_SPIKE, "lau": K_LAU, "harv": K_HARV, "sent": K_SENT}[kind]
            m.bt[v] = T_OWN if team == "own" else T_ENEMY
            m.bid[v] = 50 + len(m.bid)
            if s == "enemy_spike":            # an enemy spike is a known turret (eturret) with 40 HP
                m.eturret[v] = (K_SPIKE, 0)
                ct.hps[m.bid[v]] = 40
    if eturret:
        m.eturret[m.idx(*eturret)] = (K_SPIKE, 0)
    rr = R(m)
    if hold is not None:
        rr.rj = {"s": "hold", "t": nb[hold], "t0": 0}
    for r in rounds:
        out = rr.raid_unbox(ct, r, here, (8, 8))
    print("%-34s -> ret=%s calls=%s marks=%s dead=%s" % (name, out if not out else ("claim", m.xy(out[0])), ct.calls,
                                                       [x[0] for x in rr.marks], getattr(rr, "rbox_dead", None)))


case("open side -> nothing", ["wall", "wall", "wall", None])
case("1 own barrier + own spike", ["own_bar", "wall", "own_spike", "wall"])
case("1 own launcher + walls -> no destroy", ["own_lau", "wall", "wall", "wall"])
case("1 own spike held -> not boxed work", ["own_spike", "wall", "wall", "wall"], hold=0)
case("1 own spike, bot side -> wait", ["own_spike", "bot", "wall", "wall"])
case("2 enemy mine (user case)", ["wall", "emine", "wall", "wall"])
case("2 enemy mine, Ti 1", ["wall", "emine", "wall", "wall"], ti=1)
case("5 bots + walls -> wait", ["bot", "wall", "bot", "wall"])
case("4 enemy barriers", ["enemy_bar", "enemy_bar", "wall", "wall"])
case("4 enemy barrier, Ti 0 -> waits", ["enemy_bar", "wall", "wall", "wall"], ti=0)
case("4 enemy barrier under spike, hp 12", ["enemy_bar", "wall", "wall", "wall"], eturret=(6, 6), hp=12)
case("stuck: enemy spike + walls", ["enemy_spike", "wall", "wall", "wall"])
case("walls only, rounds 10 and 12 -> sd", ["wall", "wall", "wall", "wall"], rounds=(10, 11, 12))
