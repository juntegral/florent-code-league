"""Exactness + speed of nav.walk_dist_field, nav._walk and ledger._upstream, new bot dir vs old bot dir, on random boards.
  .venv/bin/python -I experiments/2026-12-04-perf/eqcheck.py NEW_BOT_DIR OLD_BOT_DIR"""
import importlib.util
import random
import sys
import time
import types

NEW, OLD = sys.argv[1], sys.argv[2]
sys.path.insert(0, NEW)
import nav  # noqa: E402
import ledger  # noqa: E402
import mem as M  # noqa: E402
from const import CD  # noqa: E402


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


nav0, led0 = load("nav0", OLD + "/nav.py"), load("led0", OLD + "/ledger.py")
ws0 = load("ws0", OLD + "/wallsite.py")
import wallsite  # noqa: E402


class F:
    pass


random.seed(1)
bad = 0
t0 = t1 = u0 = u1 = w0 = w1 = b0 = b1 = 0.0
for trial in range(300):
    W, H = random.choice([(30, 30), (44, 24), (12, 20)])
    m = F()
    m.W, m.H, m.N = W, H, W * H
    m.env = bytearray(random.choice([0, 0, 0, 0, 1, 2]) for _ in range(m.N))
    m.bk = bytearray(random.choice([0, 0, 0, 1, 1, 2, 3, 4, 5]) for _ in range(m.N))
    m.bt = bytearray(random.choice([1, 2]) for _ in range(m.N))
    m.bdir = bytearray(random.choice([0, 1, 2, 3, 4]) for _ in range(m.N))
    o4 = random.choice([(0, 1, 2, 3), (2, 1, 0, 3), (0, 3, 2, 1)])
    m.cd4 = tuple((d, CD[d][0], CD[d][1]) for d in o4)
    m.nb4 = types.MethodType(M.Mem.nb4, m)
    st = random.randrange(m.N)
    dz = set(random.sample(range(m.N), 20))
    nav.walk_dist_field(m, st, 3000, dz)          # warm the neighbour tables (built once per board in a game)
    ledger._upstream(m, st, 1, lambda h: True)
    a = time.process_time(); x = nav0.walk_dist_field(m, st, 3000, dz); t0 += time.process_time() - a
    a = time.process_time(); y = nav.walk_dist_field(m, st, 3000, dz); t1 += time.process_time() - a
    bad += x != y or list(x) != list(y)
    m.obot = set(random.sample(range(m.N), 6))
    m.ebot = {t: 1 for t in random.sample(range(m.N), 4)}
    goals = set(random.sample(range(m.N), 3))
    av = set(random.sample(range(m.N), 10))
    a = time.process_time(); x = nav0._walk(m, st, goals, av, 3000, dz); w0 += time.process_time() - a
    a = time.process_time(); y = nav._walk(m, st, goals, av, 3000, dz); w1 += time.process_time() - a
    bad += x != y
    blk = set(random.sample(range(m.N), 5))
    a = time.process_time(); x = ws0._bfs(m, st, blk); b0 += time.process_time() - a
    a = time.process_time(); y = wallsite._bfs(m, st, blk); b1 += time.process_time() - a
    bad += x != y or list(x) != list(y)
    for team in (1, 2):
        a = time.process_time(); p = led0._upstream(m, st, team, lambda h: True); u0 += time.process_time() - a
        a = time.process_time(); q = ledger._upstream(m, st, team, lambda h: True); u1 += time.process_time() - a
        bad += p != q
print("mismatch", bad, "walk_dist_field %.4fs -> %.4fs" % (t0, t1), "_upstream %.4fs -> %.4fs" % (u0, u1),
      "_walk %.4fs -> %.4fs" % (w0, w1), "wallsite._bfs %.4fs -> %.4fs" % (b0, b1))
