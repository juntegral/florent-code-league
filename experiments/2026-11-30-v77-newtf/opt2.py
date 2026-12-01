#!/usr/bin/env python3
"""v77 race-order hill-climb from the NEW TF's observed order (docs/build-v77-new-tf-2026-11-30.md).
Like experiments/2026-11-29-v62-race-opt/opt.py, but (1) the start is TF's order of each seat (make_data outputs of
extract_all.py: DATA files, one per seat), (2) the objective is lexicographic (Ti collected, Ti stored) vs an idle
opponent - the first and third tiebreaks (the second, live harvesters, is kept: no harvester build is ever dropped),
(3) more mutations: a builder's death 1-3 rounds earlier (after its last op), pulse r0 / r1 +-1, tails 1-3 earlier only
for ops up to round LATE (default 999), drops of one conveyor / splitter build.
  python3 -I opt2.py MAP BASE SCR OUT.json DATA.py [DATA.py ...] [--passes 3] [--late 999] [--par 4]"""
import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-29-v62-race-opt"))
from evalsched import Evaluator, load_scheds  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("map")
ap.add_argument("base")
ap.add_argument("scr")
ap.add_argument("out")
ap.add_argument("data", nargs="+")
ap.add_argument("--passes", type=int, default=3)
ap.add_argument("--late", type=int, default=999)
ap.add_argument("--par", type=int, default=4)
ap.add_argument("--later", action="store_true")
ap.add_argument("--only", nargs="*", help="mutation kinds to keep (drop tail pulse death spawn)")
ap.add_argument("--seats", nargs="*", help="cores as x,y (default: every seat in DATA)")
a = ap.parse_args()
m = a.map
sc = load_scheds(os.path.join(ROOT, "bots", "v15", "race_sched_data.py"))
start = {}
for f in a.data:
    for core, seat in load_scheds(f)[m].items():
        start[core] = seat
sc[m] = {**sc[m], **start}


class Ev(Evaluator):
    def run(self, cands):
        with ThreadPoolExecutor(a.par) as ex:
            return list(ex.map(lambda c: self.one(*c), cands))


ev = Ev(a.base, a.scr, sc)


def cp(seat):
    return {"src": seat["src"], "team": seat["team"], "final": seat["final"], "spawns": list(seat["spawns"]),
            "deaths": list(seat["deaths"]), "ops": {k: list(v) for k, v in seat["ops"].items()}}


def key(v):
    return (v[0], v[1]) if v[2] == 0 and v[0] >= 0 else (-1, -1)


def mutations(seat):
    out = []
    for k, ops in seat["ops"].items():
        for i, op in enumerate(ops):
            if op[0] == "b" and op[2] in ("conveyor", "splitter"):
                s = cp(seat)
                del s["ops"][k][i]
                out.append(("drop b%d#%d %s" % (k, i, op[2:5]), s))
            if op[0] in ("m", "b", "d") and i > 0 and op[1] <= a.late:
                for d in (1, 2, 3):
                    if op[1] - d < ops[i - 1][1]:
                        break
                    s = cp(seat)
                    s["ops"][k] = ops[:i] + [(b[0], b[1] - d) + tuple(b[2:]) if b[0] in ("m", "b", "d") else b
                                             for b in ops[i:]]
                    out.append(("tail b%d#%d r%d -%d" % (k, i, op[1], d), s))
                for d in ((1, 2) if a.later else ()):  # --later: the tail 1-2 rounds later (another builder's build first)
                    s = cp(seat)
                    s["ops"][k] = ops[:i] + [(b[0], b[1] + d) + tuple(b[2:]) if b[0] in ("m", "b", "d") else b
                                             for b in ops[i:]]
                    out.append(("tail b%d#%d r%d +%d" % (k, i, op[1], d), s))
            if op[0] in ("p", "q"):
                for j, d in ((1, -1), (1, 1), (2, -1), (2, 1)):
                    s = cp(seat)
                    q = list(op)
                    q[j] += d
                    s["ops"][k][i] = tuple(q)
                    out.append(("pulse b%d %s %+d" % (k, "r0" if j == 1 else "r1", d), s))
        dth = seat["deaths"][k] if k < len(seat["deaths"]) else None
        last = max([op[2] if op[0] in ("p", "q") else op[1] for op in ops], default=0)
        if dth is not None:
            for d in (1, 2, 3):
                if dth - d < last:  # race.die_now: the death round may be the last op round
                    break
                s = cp(seat)
                s["deaths"][k] = dth - d
                out.append(("death b%d %d -%d" % (k, dth, d), s))
        if k < len(seat["spawns"]) and seat["spawns"][k][0] > 0:  # the core spawns this builder d rounds earlier / later
            for d in (-10, -5, -3, -2, -1, 1, 2, 3, 5, 10):
                r0, x, y = seat["spawns"][k]
                if r0 + d < 0:
                    continue
                s = cp(seat)
                s["spawns"][k] = (r0 + d, x, y)
                out.append(("spawn b%d r%d %+d" % (k, r0, d), s))
    if a.only:
        out = [m for m in out if m[0].split()[0] in a.only]
    return out


best = {}
cores = [tuple(int(t) for t in c.split(",")) for c in a.seats] if a.seats else sorted(start)
for core in cores:
    seat = start[core]
    b0 = ev.run([(m, core, seat)])[0]
    print("seat", core, "TF order", b0, flush=True)
    cur, curk = seat, key(b0)
    for ps in range(a.passes):
        muts = mutations(cur)
        res = ev.run([(m, core, s) for _, s in muts])
        ranked = sorted(zip(res, range(len(muts))), key=lambda t: key(t[0]), reverse=True)
        print("  pass %d: %d mutations, top %s" % (ps, len(muts), [(muts[j][0], v) for v, j in ranked[:5]]), flush=True)
        improved = False
        for v, j in ranked:
            if key(v) <= curk:
                break
            print("  pass %d accept %s %s" % (ps, muts[j][0], v), flush=True)
            cur, curk = muts[j][1], key(v)
            improved = True
            break
        if not improved:
            break
    best["%d,%d" % core] = {"ti": curk[0], "stock": curk[1], "seat": cur}
    print("seat", core, "best", curk, "games", ev.n, flush=True)
    json.dump({k: {"ti": v["ti"], "stock": v["stock"], "seat": {**v["seat"], "ops": {str(kk): vv for kk, vv in v["seat"]["ops"].items()}}}
               for k, v in best.items()}, open(a.out, "w"))
