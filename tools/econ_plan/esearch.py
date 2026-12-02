"""Engine-in-the-loop order search (docs/build-own-econ-plan-2026-12-02.md 3.3절).

The model (sim.py) is exact on the replay-checked orders but drifts on some of our layouts (a harvester beside two
tiles of one route: the engine's choice between them is not the model's), so the score here is the real engine's
r1000 tuple (engine_eval.py, vs an idle bot: the race maps' sides never meet). The model still times the ops
(timing.py) and throws away deadlocked programs. Hill climbing with restarts over: builder count, route -> builder,
route order, lay direction, spawn rounds, pulse start / keep, the late second pulser's spawn round / keep.
  python3 -I esearch.py MAP CX CY BASE SCR LAYOUT.json OUT.jsonl [--evals N] [--par P] [--seed S] [--init FILE.json]"""
import json
import os
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import board as B  # noqa: E402
import engine_eval as E  # noqa: E402
import plan as PL  # noqa: E402
import pulse2 as P2  # noqa: E402
import routes as RT  # noqa: E402


class Cand:
    def __init__(self, nb, assign, order, inward, spawn, r0, keep, p2s=None, p2k=0):
        self.nb, self.assign, self.order, self.inward, self.spawn = nb, assign, order, inward, spawn
        self.r0, self.keep, self.p2s, self.p2k = r0, keep, p2s, p2k

    def copy(self):
        return Cand(self.nb, list(self.assign), list(self.order), dict(self.inward), list(self.spawn), self.r0,
                    self.keep, self.p2s, self.p2k)

    def js(self):
        return {"nb": self.nb, "assign": self.assign, "order": self.order,
                "inward": {str(k): v for k, v in self.inward.items()}, "spawn": self.spawn, "r0": self.r0,
                "keep": self.keep, "p2s": self.p2s, "p2k": self.p2k}


def load_plan(router, f):
    d = json.load(open(f))
    pl = RT.Plan()
    pl.groups = [[tuple(o) for o in g] for g in d["groups"]]
    pl.inlets = [tuple(i) for i in d["inlets"]]
    pl.routes = [[tuple(t) for t in r] if r else None for r in d["routes"]]
    pl.pulse = tuple(d["pulse"]) if d.get("pulse") else None
    pl.out = []
    router.orient(pl)
    pl.cost = (0, sum(len(r) for r in pl.routes if r))
    return pl


def seat_of(b, core, plan, c, rt2):
    import copy
    p = copy.deepcopy(plan)
    p2 = (rt2, c.p2s, c.p2k) if (c.p2s is not None and rt2) else None
    try:
        seat, t, skips = PL.make(b, core, p, c.nb, p.pulse, r0=c.r0, keep=c.keep, spawn_rounds=c.spawn,
                                 route_order=c.order, assign=c.assign, inward_pref=c.inward, p2=p2)
    except (RuntimeError, ValueError, KeyError):
        return None, None
    if skips:
        return None, t
    return seat, t


def mutate(c, rnd, gis):
    d = c.copy()
    m = rnd.random()
    if m < 0.18:
        j = rnd.randrange(len(d.assign))
        d.assign[j] = rnd.randrange(d.nb)
    elif m < 0.34:
        i, j = rnd.randrange(len(d.order)), rnd.randrange(len(d.order))
        d.order[i], d.order[j] = d.order[j], d.order[i]
        d.assign[i], d.assign[j] = d.assign[j], d.assign[i]
    elif m < 0.46:
        g = rnd.choice(gis)
        d.inward[g] = not d.inward.get(g, False)
    elif m < 0.58:
        k = rnd.randrange(d.nb)
        d.spawn[k] = max(0, d.spawn[k] + rnd.choice((-4, -2, -1, 1, 2, 4, 10)))
    elif m < 0.68:
        d.r0 = max(0, d.r0 + rnd.choice((-30, -10, -3, 3, 10, 30)))
    elif m < 0.76:
        d.keep = max(0, d.keep + rnd.choice((-30, -10, -3, 3, 10, 30)))
    elif m < 0.9:
        if d.p2s is None:
            d.p2s = rnd.choice((800, 850, 880, 900))
        else:
            d.p2s = d.p2s + rnd.choice((-40, -10, -3, 3, 10, 40))
            if d.p2s > 985 or rnd.random() < 0.1:
                d.p2s = None
    else:
        d.p2k = max(0, d.p2k + rnd.choice((-20, -5, 5, 20)))
    return d


def main():
    a = sys.argv[1:]
    m, core, base, scr, lay, out = a[0], (int(a[1]), int(a[2])), a[3], a[4], a[5], a[6]
    opt = {a[i]: a[i + 1] for i in range(7, len(a) - 1) if a[i].startswith("--")}
    n_eval = int(opt.get("--evals", 200))
    par = int(opt.get("--par", 3))
    rnd = random.Random(int(opt.get("--seed", 1)))
    b = B.Board(m)
    ro = RT.Router(b, core)
    plan = load_plan(ro, lay)
    rt2 = P2.second_pulse(ro, plan)
    gis = [gi for gi, r in enumerate(plan.routes) if r]
    os.makedirs(scr, exist_ok=True)
    fo = open(out, "a")
    best = None
    if "--init" in opt:
        d = json.load(open(opt["--init"]))["cand"]
        best = (None, Cand(d["nb"], d["assign"], d["order"], {int(k): v for k, v in d["inward"].items()}, d["spawn"],
                           d["r0"], d["keep"], d.get("p2s"), d.get("p2k", 0)))

    def fresh():
        nb = rnd.choice((2, 3, 3, 4))
        order = sorted(gis, key=lambda gi: len(plan.routes[gi]) / max(1, len(plan.groups[gi])) + rnd.random() * 3)
        assign = [rnd.randrange(nb) for _ in order]
        for k in range(nb):
            if k not in assign:
                assign[rnd.randrange(len(assign))] = k
        return Cand(nb, assign, order, {}, list(range(nb)), rnd.choice((0, 40)), 0, rnd.choice((None, 880)), 0)

    def run(c, tag):
        seat, t = seat_of(b, core, plan, c, rt2)
        if seat is None:
            return None
        row = E.evaluate(base, scr, m, core, seat, b.cores, tag)
        row["model"] = list(t)
        return row, seat

    done = 0
    t0 = time.time()
    while done < n_eval:
        batch = []
        for _ in range(par):
            if best is None or rnd.random() < 0.08:
                batch.append(fresh())
            else:
                c = mutate(best[1], rnd, gis)
                if rnd.random() < 0.3:
                    c = mutate(c, rnd, gis)
                batch.append(c)
        with ThreadPoolExecutor(par) as ex:
            res = list(ex.map(lambda ic: run(ic[1], "e%d_%d" % (done, ic[0])), enumerate(batch)))
        for c, r in zip(batch, res):
            done += 1
            if r is None:
                continue
            row, seat = r
            k = E.key(row)
            rec = {"res": row.get("res"), "model": row["model"], "tb": row.get("tb"), "tle": row.get("tle"),
                   "cand": c.js()}
            fo.write(json.dumps(rec) + "\n")
            fo.flush()
            if best is None or best[0] is None or k > best[0]:
                best = (k, c, seat, row)
                print("eval %d (%.0fs) engine %s model %s nb %d p2 %s" % (done, time.time() - t0, row["res"],
                                                                         row["model"], c.nb, c.p2s), flush=True)
                json.dump({"res": row["res"], "model": row["model"], "cand": c.js(), "seat": seat},
                          open(out + ".best.json", "w"), default=list)
    print("best", best[0] if best else None)


if __name__ == "__main__":
    main()
