"""CPU time of nav.walk / hop.route / hop.eta_field on a 30x30 board (the largest map size, florent-docs.md 1384) with
random walls, all seen or half seen. The ladder allows 10 ms per unit per round.
  /home/user/florent-code-league/.venv/bin/python experiments/2026-12-02-v16/nav_bench.py [BOT_DIR]"""
import os
import random
import sys
import time

BOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "..",
                                                                         "bots", "v16"))
sys.path.insert(0, BOT)
import const  # noqa: E402
import hop  # noqa: E402
import nav  # noqa: E402
from mem import Mem  # noqa: E402


class Ct:
    def get_map_width(self):
        return 30

    def get_map_height(self):
        return 30

    def get_team(self):
        return 0

    def get_pit(self):
        return None


def board(seen_half, seed):
    rnd = random.Random(seed)
    m = Mem(Ct())
    for y in range(30):
        for x in range(30):
            if seen_half and x >= 15:
                continue
            m.env[y * 30 + x] = const.E_WALL if rnd.random() < 0.18 else const.E_EMPTY
    m.vis = [i for i in range(m.N) if m.env[i]][:70]
    m.round = 1
    return m


def ms(f, n=20):
    t = time.perf_counter()
    for _ in range(n):
        f()
    return 1000 * (time.perf_counter() - t) / n


for half in (False, True):
    worst = {"walk": 0, "route0": 0, "route": 0, "eta": 0, "eta_hop": 0}
    for seed in range(5):
        m = board(half, seed)
        s, g = 1 * 30 + 1, 28 * 30 + 28
        m.env[s] = m.env[g] = const.E_EMPTY
        worst["walk"] = max(worst["walk"], ms(lambda: nav.walk(m, s, {g})))
        worst["route0"] = max(worst["route0"], ms(lambda: hop.route(m, s, {g}, 0, 20)))
        worst["route"] = max(worst["route"], ms(lambda: hop.route(m, s, {g}, 200, 20)))
        worst["eta"] = max(worst["eta"], ms(lambda: hop.eta_field(m, [s]), 5))
        worst["eta_hop"] = max(worst["eta_hop"], ms(lambda: hop.eta_field(m, [(s, 0), (s + 1, 0)], hops=True), 5))
    print("half seen" if half else "all seen ", " ".join("%s=%.2fms" % kv for kv in worst.items()))
