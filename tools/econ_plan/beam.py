"""Beam search layout (docs/build-own-econ-plan-2026-12-02.md 3.1절).

Over the inlets in angular order (both turning senses): at each inlet pick a group of the ores left (or none) and lay
its route for real (routes.Router.route, avoiding the routes laid before); rank partial layouts by real tiles + a lower
bound for the ores left (each needs its cheapest share of an approximate route, partition.Partitioner). Real laying is
what the plain partition misses: routes cannot cross, so which inlet a group can reach depends on the routes already
laid (the core's far-side inlets are reached only round the core)."""
import math
import time

from partition import Partitioner
from routes import Plan


def beam_layout(router, pulse, pinlet=None, spread=12, width=60, branch=25, log=print, senses=(1, -1)):
    if pinlet is None:
        best = None
        for i in router.inl:
            p = router.build([[pulse]], [i], pulse=pulse)
            if p.cost[0] == 0 and (best is None or p.cost[1] < best[1]):
                best = (i, p.cost[1])
        pinlet = best[0]
    t0 = time.time()
    pt = Partitioner(router, pulse, spread=spread)
    inl = [i for i in router.inl if i != pinlet]
    cost = {}
    for g in pt.candidates():
        for i in inl:
            c = pt.gcost(i, list(g))
            if c < 10 ** 6:
                cost[(g, i)] = c
    lb = {}
    for o in pt.ores:
        v = [c / len(g) for (g, i), c in cost.items() if o in g]
        lb[o] = min(v) if v else 10 ** 6
    log("approx costs %d pairs in %.1fs" % (len(cost), time.time() - t0))
    allh = set(router.ores)
    pr = router.route(pinlet, [pulse], set(), allh - {pulse})
    base_used = frozenset(pr[1])

    def ang(t):
        return math.atan2(t[1] - router.cy, t[0] - router.cx)
    a0 = ang(pinlet)
    results = []
    for sense in senses:
        order = sorted(inl, key=lambda t: (sense * (ang(t) - a0)) % (2 * math.pi))
        beam = [(len(pr[1]), frozenset(pt.ores), base_used, [])]
        for li, i in enumerate(order):
            left_inl = len(order) - li - 1
            nxt = []
            for cst, left, used, chosen in beam:
                if len(left) <= 4 * left_inl:
                    nxt.append((cst, left, used, chosen))
                opts = [(c, g) for (g, ii), c in cost.items() if ii == i and g <= left and len(left - g) <= 4 * left_inl]
                opts.sort(key=lambda x: x[0] - 3 * len(x[1]))
                for c, g in opts[:branch]:
                    r = router.route(i, list(g), set(used), allh)
                    if r is None:
                        continue
                    nxt.append((cst + len(r[1]), left - g, used | frozenset(r[1]), chosen + [(g, i, r[1])]))
            nxt.sort(key=lambda x: x[0] + sum(lb[o] for o in x[1]))
            beam = nxt[:width]
            log("  inlet %s: %d states, best left %s" % (i, len(nxt), min([len(b[1]) for b in beam] or [None])))
        done = [b for b in beam if not b[1]]
        for cst, left, used, chosen in done:
            results.append((cst, chosen))
        log("sense %d: complete %d best %s (%.1fs)" % (sense, len(done), min([c for c, _ in results] or [None]),
                                                     time.time() - t0))
    if not results:
        return None
    results.sort(key=lambda x: x[0])
    cst, chosen = results[0]
    p = Plan()
    p.pulse = pulse
    p.groups = [[pulse]] + [sorted(g) for g, i, r in chosen]
    p.inlets = [pinlet] + [i for g, i, r in chosen]
    p.routes = [pr[1]] + [r for g, i, r in chosen]
    p.out = []
    router.orient(p)
    p.cost = (0, sum(len(r) for r in p.routes))
    return p
