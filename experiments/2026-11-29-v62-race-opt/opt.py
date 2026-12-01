#!/usr/bin/env python3
"""v62 race-schedule hill-climb on one map (docs/build-v62-race-opt-2026-11-29.md). Per seat, starting from the data in
bots/v15/race_sched_data.py: (1) the pulse as a budgeted pulse ("q", r0, r1, x, y, keep) over a grid of r0 / r1;
(2) greedy passes of single mutations, each accepted when the seat's titanium collected at r1000 (vs idle, seed 1)
goes up: drop one conveyor / splitter build; move the tail of one builder's order (ops i..) 1-3 rounds earlier;
the pulse's r1 one round later / earlier. Prints every accepted step and writes the best seats to OUT.json.
  python3 -I opt.py MAP BASE SCR OUT.json [passes]"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from evalsched import Evaluator, load_scheds  # noqa: E402

m, base, scr, outp = sys.argv[1:5]
passes = int(sys.argv[5]) if len(sys.argv) > 5 else 2
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sc = load_scheds(os.path.join(ROOT, "bots", "v15", "race_sched_data.py"))
ev = Evaluator(base, scr, sc)


def cp(seat):
    return {"src": seat["src"], "team": seat["team"], "final": seat["final"], "spawns": list(seat["spawns"]),
            "deaths": list(seat["deaths"]), "ops": {k: list(v) for k, v in seat["ops"].items()}}


def pulses(seat):
    return [(k, i) for k, ops in seat["ops"].items() for i, a in enumerate(ops) if a[0] in ("p", "q")]


def to_q(seat, r0=None, r1=None, keep=0):
    s = cp(seat)
    for k, i in pulses(s):
        a = s["ops"][k][i]
        s["ops"][k][i] = ("q", a[1] if r0 is None else r0, a[2] if r1 is None else r1, a[3], a[4],
                          a[5] if a[0] == "q" and keep is None else (keep or 0))
    return s


def mutations(seat):
    out = []
    for k, ops in seat["ops"].items():
        for i, a in enumerate(ops):
            if a[0] == "b" and a[2] in ("conveyor", "splitter"):
                s = cp(seat)
                del s["ops"][k][i]
                out.append(("drop b%d#%d %s" % (k, i, a[2:5]), s))
            if a[0] in ("m", "b", "d") and i > 0:
                for d in (1, 2, 3):
                    lo = ops[i - 1][1]
                    if a[1] - d < lo:
                        break
                    s = cp(seat)
                    s["ops"][k] = ops[:i] + [(b[0], b[1] - d) + tuple(b[2:]) if b[0] in ("m", "b", "d") else b
                                             for b in ops[i:]]
                    out.append(("tail b%d#%d -%d" % (k, i, d), s))
            if a[0] in ("p", "q"):
                for d in (-1, 1):
                    s = cp(seat)
                    s["ops"][k][i] = (a[0], a[1], a[2] + d) + tuple(a[3:])
                    out.append(("r1 b%d %+d" % (k, d), s))
    return out


best = {}
for core, seat in sc[m].items():
    b0 = ev.run([(m, core, seat)])[0]
    print("seat", core, "observed order", b0, flush=True)
    cur, curv = seat, b0[0]
    grid = []
    p = pulses(seat)
    if p:
        a = seat["ops"][p[0][0]][p[0][1]]
        for r0 in sorted({a[1], a[1] - 20, a[1] - 60, 60}):
            for r1 in (a[2], a[2] + 1, a[2] + 2, a[2] + 4):
                grid.append(("q r0=%d r1=%d" % (r0, r1), to_q(seat, r0, r1)))
    res = ev.run([(m, core, s) for _, s in grid])
    for (n, s), v in zip(grid, res):
        print("  grid", n, v, flush=True)
        if v[2] == 0 and v[0] > curv:
            cur, curv = s, v[0]
    print("seat", core, "after grid", curv, flush=True)
    for ps in range(passes):
        improved = False
        muts = mutations(cur)
        res = ev.run([(m, core, s) for _, s in muts])
        ranked = sorted(zip(res, range(len(muts))), key=lambda t: -t[0][0])
        for v, j in ranked:
            if v[0] <= curv or v[2]:
                break
            n, s = muts[j]
            # re-check on top of the current best (mutations were made against the pass start)
            if cur is not muts[0][1]:
                pass
            v2 = ev.run([(m, core, s)])[0]
            if v2[0] > curv and v2[2] == 0:
                print("  pass %d accept %s %s -> %d" % (ps, n, v2, v2[0]), flush=True)
                cur, curv = s, v2[0]
                improved = True
                break
        if not improved:
            break
    best[str(core)] = {"ti": curv, "seat": cur}
    print("seat", core, "best", curv, "games", ev.n, flush=True)

json.dump({k: {"ti": v["ti"], "seat": {**v["seat"], "ops": {str(kk): vv for kk, vv in v["seat"]["ops"].items()}}}
           for k, v in best.items()}, open(outp, "w"))
