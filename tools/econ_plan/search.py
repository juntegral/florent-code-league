"""Order search on the model (docs/build-own-econ-plan-2026-12-02.md 3.3절).

Layouts come from routes.Router.search (pulse ore given or tried in turn). For a layout, the build program is searched
by random restarts + hill climbing on the model's r1000 tuple (sim.py, exact on the replay-checked orders): builder
count, which builder lays which route and in what order (list), the lay direction of each route, the spawn rounds, the
pulse's start round and keep (stock left after a pulse). An order is valid only when every op is done in the model
with STUCK 25 (no skip) - deadlocks of two builders in a corridor show up as skips and are thrown away.
  python3 -I search.py MAP CX CY OUT.json [--pulses X,Y;X,Y] [--layouts N] [--iters N] [--seed S] [--time SEC]"""
import json
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import board as B  # noqa: E402
import plan as PL  # noqa: E402
import routes as RT  # noqa: E402


def key(t):
    return tuple(t)


class Cand:
    def __init__(self, nb, assign, order, inward, spawn, r0, keep):
        self.nb, self.assign, self.order, self.inward, self.spawn, self.r0, self.keep = nb, assign, order, inward, spawn, r0, keep

    def copy(self):
        return Cand(self.nb, list(self.assign), list(self.order), dict(self.inward), list(self.spawn), self.r0, self.keep)


def evaluate(b, core, plan, c):
    try:
        seat, t, skips = PL.make(b, core, plan, c.nb, plan.pulse, r0=c.r0, keep=c.keep, spawn_rounds=c.spawn,
                                 route_order=c.order, assign=c.assign, inward_pref=c.inward)
    except RuntimeError:
        return None, None
    if skips:
        return None, seat
    return tuple(t), seat


def mutate(c, rnd, gis):
    d = c.copy()
    m = rnd.random()
    if m < 0.25:
        j = rnd.randrange(len(d.assign))
        d.assign[j] = rnd.randrange(d.nb)
    elif m < 0.45:
        i, j = rnd.randrange(len(d.order)), rnd.randrange(len(d.order))
        d.order[i], d.order[j] = d.order[j], d.order[i]
        d.assign[i], d.assign[j] = d.assign[j], d.assign[i]
    elif m < 0.6:
        g = rnd.choice(gis)
        d.inward[g] = not d.inward.get(g, False)
    elif m < 0.75:
        k = rnd.randrange(d.nb)
        d.spawn[k] = max(0, d.spawn[k] + rnd.choice((-3, -1, 1, 3, 8)))
    elif m < 0.88:
        d.r0 = max(0, d.r0 + rnd.choice((-20, -5, 5, 20)))
    else:
        d.keep = max(0, d.keep + rnd.choice((-20, -5, 5, 20)))
    return d


def search_layout(b, core, plan, rnd, iters, deadline, log):
    gis = [gi for gi, r in enumerate(plan.routes) if r]
    best = None
    tries = 0
    while tries < iters and time.time() < deadline:
        tries += 1
        if best is None or rnd.random() < 0.15:
            nb = rnd.choice((2, 3, 3, 4))
            order = sorted(gis, key=lambda gi: len(plan.routes[gi]) / max(1, len(plan.groups[gi])) + rnd.random() * 3)
            assign = [rnd.randrange(nb) for _ in order]
            for k in range(nb):          # every builder gets a route
                if k not in assign:
                    assign[rnd.randrange(len(assign))] = k
            c = Cand(nb, assign, order, {}, list(range(nb)), rnd.choice((0, 40, 80)), rnd.choice((0, 0, 20)))
        else:
            c = mutate(best[1], rnd, gis)
        t, seat = evaluate(b, core, plan, c)
        if t is None:
            continue
        if best is None or t > best[0]:
            best = (t, c, seat)
            log("  it %d nb %d tuple %s" % (tries, c.nb, t))
    return best


def main():
    a = sys.argv[1:]
    m, core, out = a[0], (int(a[1]), int(a[2])), a[3]
    opt = {a[i]: a[i + 1] for i in range(4, len(a) - 1) if a[i].startswith("--")}
    b = B.Board(m)
    rnd = random.Random(int(opt.get("--seed", 1)))
    ro = RT.Router(b, core)
    pulses = [tuple(int(x) for x in p.split(",")) for p in opt["--pulses"].split(";")] if "--pulses" in opt else \
        sorted(ro.ores, key=ro.d)[:6]
    deadline = time.time() + float(opt.get("--time", 1800))
    nl = int(opt.get("--layouts", 2))
    results = []

    def log(s):
        print(s, flush=True)
    lays = []
    if "--layout" in opt:            # saved layouts (beam.py / t_beam): JSON with groups, inlets, routes, pulse
        for f in opt["--layout"].split(";"):
            d = json.load(open(f))
            pl = RT.Plan()
            pl.groups = [[tuple(o) for o in g] for g in d["groups"]]
            pl.inlets = [tuple(i) for i in d["inlets"]]
            pl.routes = [[tuple(t) for t in r] if r else None for r in d["routes"]]
            pl.pulse = tuple(d["pulse"]) if d.get("pulse") else None
            pl.out = []
            ro.orient(pl)
            pl.cost = (0, sum(len(r) for r in pl.routes if r))
            lays.append((pl.pulse, pl))
    for p in ([] if lays else pulses):
        for li in range(nl):
            lays.append((p, None))
    for li, (p, plan0) in enumerate(lays):
        if True:
            if time.time() > deadline:
                break
            plan = plan0 or ro.search(p, iters=int(opt.get("--liters", 150)), seed=rnd.randrange(10 ** 6))
            log("pulse %s layout %d cost %s splitters %d" % (p, li, plan.cost, len(plan.split)))
            if plan.cost[0] > 0:
                continue
            best = search_layout(b, core, plan, rnd, int(opt.get("--iters", 60)), deadline, log)
            if best:
                results.append((best[0], p, li, best[2], plan))
    results.sort(key=lambda x: x[0], reverse=True)
    js = []
    for t, p, li, seat, plan in results:
        js.append({"model": list(t), "pulse": p, "layout": li, "seat": seat,
                   "plan": {"groups": plan.groups, "inlets": plan.inlets, "routes": plan.routes,
                            "split": sorted(plan.split), "pulse": plan.pulse, "cost": plan.cost}})
    json.dump(js, open(out, "w"), default=list)
    for r in js[:5]:
        print(r["model"], r["pulse"], r["layout"], r["plan"]["cost"])


if __name__ == "__main__":
    main()
